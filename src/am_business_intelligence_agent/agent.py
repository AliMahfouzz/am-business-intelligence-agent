from typing import Literal, Protocol

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    model_validator,
)

from .tools import (
    ToolCall,
    ToolRegistry,
    ToolResult,
)


class AgentDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    action: Literal[
        "call_tool",
        "respond",
    ]

    tool_call: ToolCall | None = None
    answer: str | None = None

    @model_validator(mode="after")
    def validate_action(self):

        if self.action == "call_tool":

            if self.tool_call is None:
                raise ValueError(
                    "A tool call is required."
                )

            if self.answer is not None:
                raise ValueError(
                    "Tool calls must not contain an answer."
                )

        elif self.action == "respond":

            if self.tool_call is not None:
                raise ValueError(
                    "Final answers must not contain tool calls."
                )

            if not self.answer or not self.answer.strip():
                raise ValueError(
                    "A final answer is required."
                )

        return self


class AgentPlanner(Protocol):

    def decide(
        self,
        question: str,
        tools: list[dict],
        history: list[ToolResult],
    ) -> AgentDecision:
        ...


class AgentResult(BaseModel):

    question: str

    status: Literal[
        "completed",
        "no_evidence",
        "step_limit",
        "planner_error",
    ]

    answer: str

    trace: list[ToolResult]


class BusinessAgent:

    def __init__(
        self,
        registry: ToolRegistry,
        planner: AgentPlanner,
        max_steps: int = 6,
    ):

        if max_steps < 1:
            raise ValueError(
                "max_steps must be positive."
            )

        self.registry = registry
        self.planner = planner
        self.max_steps = max_steps

    def run(self, question: str) -> AgentResult:

        question = question.strip()

        if not question:
            raise ValueError(
                "The question cannot be empty."
            )

        history = []

        for _ in range(self.max_steps):

            try:

                decision = AgentDecision.model_validate(
                    self.planner.decide(
                        question=question,
                        tools=self.registry.definitions(),
                        history=history.copy(),
                    )
                )

            except (
                ValidationError,
                ValueError,
            ) as error:

                return AgentResult(
                    question=question,
                    status="planner_error",
                    answer=f"Invalid planner decision: {error}",
                    trace=history,
                )

            if decision.action == "call_tool":

                call = decision.tool_call

                duplicate = any(
                    previous.success
                    and previous.name == call.name
                    and previous.arguments == call.arguments
                    for previous in history
                )

                if duplicate:

                    return AgentResult(
                        question=question,
                        status="planner_error",
                        answer=(
                            "A repeated analytical tool request "
                            "was prevented. Review the supporting "
                            "evidence or rephrase the question."
                        ),
                        trace=history,
                    )

                result = self.registry.execute(
                    decision.tool_call
                )

                history.append(result)

            elif decision.action == "respond":

                if not any(
                    result.success
                    for result in history
                ):

                    return AgentResult(
                        question=question,
                        status="no_evidence",
                        answer=(
                            "No verified analytical evidence "
                            "was obtained for this question."
                        ),
                        trace=history,
                    )

                return AgentResult(
                    question=question,
                    status="completed",
                    answer=decision.answer,
                    trace=history,
                )

        return AgentResult(
            question=question,
            status="step_limit",
            answer=(
                "The agent reached its maximum number "
                "of execution steps without a final answer."
            ),
            trace=history,
        )

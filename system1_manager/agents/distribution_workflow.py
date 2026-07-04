from google.adk.agents import LlmAgent, SequentialAgent
from ..tools.retry_config import RESILIENT_GENERATION_CONFIG, FallbackLlm
from ..tools.logistics_tools import decrement_inventory, confirm_dispatch

plan_validation_agent = LlmAgent(
    model=FallbackLlm(model="gemini-2.5-flash-lite", fallback_model="groq/llama-3.3-70b-versatile"),
    generate_content_config=RESILIENT_GENERATION_CONFIG,
    name="PlanValidationAgent",
    instruction="Review the attached plan. Confirm all required fields (e.g., location, items, route) are present. Output 'pass' or 'fail'."
)

inventory_update_agent = LlmAgent(
    model=FallbackLlm(model="gemini-2.5-flash-lite", fallback_model="groq/llama-3.3-70b-versatile"),
    generate_content_config=RESILIENT_GENERATION_CONFIG,
    name="InventoryUpdateAgent",
    instruction=(
        "Using the validated plan, call `decrement_inventory` with the resource type, quantity, "
        "and the request_id from the parsed request (pass null if none was given). "
        "If it reports the request was overridden, stop here and report that to the supervisor instead of proceeding."
    ),
    tools=[decrement_inventory],
)

dispatch_agent = LlmAgent(
    model=FallbackLlm(model="gemini-2.5-flash-lite", fallback_model="groq/llama-3.3-70b-versatile"),
    generate_content_config=RESILIENT_GENERATION_CONFIG,
    name="DispatchAgent",
    instruction=(
        "If the previous step reported the request was overridden, do not dispatch - just confirm "
        "that dispatch was skipped. Otherwise, call `confirm_dispatch` with the resource, quantity, "
        "destination, and request_id from the parsed request."
    ),
    tools=[confirm_dispatch],
)

distribution_workflow_agent = SequentialAgent(
    name="DistributionWorkflow",
    description="Executes a validated dispatch plan in a fixed, deterministic order: Validate -> Update Inventory -> Dispatch.",
    sub_agents=[
        plan_validation_agent,
        inventory_update_agent,
        dispatch_agent
    ]
)
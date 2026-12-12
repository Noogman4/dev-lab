"""Text models and explicitly supported Responses API reasoning levels."""

MODEL_LABELS = {
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gpt-6.2-astra": "GPT-6.2 Astra",
    "gpt-6.1-sol": "GPT-6.1 Sol",
    "gpt-6.1-terra": "GPT-6.1 Terra",
    "gpt-6-sol": "GPT-6 Sol",
    "gpt-6-luna": "GPT-6 Luna",
}
_EFFORTS = ("low", "medium", "high", "xhigh", "max")
_SUPPORTS_NONE = {"gpt-6.1-terra", "gpt-6-sol", "gpt-6-luna"}


def api_model_choices(existing=()):
    return {
        model: MODEL_LABELS.get(model, model) for model in (*MODEL_LABELS, *existing)
    }


def reasoning_options(model):
    if model in _SUPPORTS_NONE:
        return ("", "none", *_EFFORTS)
    if model in MODEL_LABELS:
        return ("", *_EFFORTS)
    return ("",)


def compatible_reasoning(model, effort):
    return effort if effort in reasoning_options(model) else ""

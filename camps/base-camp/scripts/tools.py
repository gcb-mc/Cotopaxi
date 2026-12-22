"""A synthetic tool and its instrumented counterpart."""

import json


TOOL_SCHEMA = {
    "type": "function",
    "name": "get_camp_weather",
    "description": "Get the synthetic weather at Base Camp.",
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
}


def get_camp_weather() -> str:
    return json.dumps({"condition": "sunny", "temperature_c": 18})


def get_camp_weather_traced(tracer) -> str:
    with tracer.start_as_current_span("tool.get_camp_weather") as span:
        span.set_attribute("tool.name", "get_camp_weather")
        return get_camp_weather()

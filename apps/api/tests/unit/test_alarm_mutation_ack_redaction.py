"""Alarm rule CRUD acks echo the rule; its webhook credentials must not come back.

The REST action endpoint returns create/update results through this serializer.
"""

from unifi_api.serializers.protect.alarms import AlarmMutationAckSerializer

SECRET = "s3cr3t-shared-key-value"


def test_mutation_ack_hides_webhook_credentials():
    rule = {
        "id": "rule-1",
        "actions": [
            {
                "action_id": "protect:webhook",
                "data": {
                    "url": f"https://receiver.example.test/hook?key={SECRET}",
                    "headers": [{"name": "X-Key", "value": SECRET}],
                },
            }
        ],
    }

    out = AlarmMutationAckSerializer().serialize_action(rule, tool_name="protect_alarm_update_rule")

    # Core hides a webhook URL inside actions whole (upstream #1233).
    assert out["data"]["actions"][0]["data"]["url"] == "***REDACTED***"
    assert SECRET not in repr(out)


def test_mutation_ack_passes_through_when_redaction_is_off():
    rule = {
        "id": "rule-1",
        "actions": [{"action_id": "protect:webhook", "data": {"url": f"https://r.example.test/h?key={SECRET}"}}],
    }

    out = AlarmMutationAckSerializer().serialize_action(
        rule, tool_name="protect_alarm_update_rule", redact_sensitive=False
    )

    assert SECRET in repr(out)

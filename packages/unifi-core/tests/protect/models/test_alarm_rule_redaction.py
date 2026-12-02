"""Alarm rule outputs must not hand back webhook credentials in clear."""

import copy

from unifi_core.protect.models.alarm_rules import redact_alarm_rule_secrets
from unifi_core.redaction import REDACTED

SECRET = "s3cr3t-shared-key-value"


def _rule(action_data, action_id="protect:webhook"):
    return {
        "id": "rule-1",
        "title": "Vehicle Arrival Rule",
        "triggers": [{"trigger_id": "protect:objects.package", "data": {}}],
        "actions": [{"action_id": action_id, "title": "Custom Webhook", "data": action_data}],
        "scope": {"mode": "include", "data": {"scope_all_cameras": ["ALL_ITEMS"]}},
    }


def _data(rule):
    return rule["actions"][0]["data"]


def test_url_query_values_are_redacted_and_names_kept():
    rule = _rule({"url": f"https://receiver.example.test/api/hook/abc?key={SECRET}&mode=x", "method": "POST"})

    out = redact_alarm_rule_secrets(rule)

    url = _data(out)["url"]
    assert SECRET not in url
    assert url == f"https://receiver.example.test/api/hook/abc?key={REDACTED}&mode={REDACTED}"


def test_url_userinfo_password_is_redacted():
    rule = _rule({"url": f"https://user:{SECRET}@receiver.example.test/hook", "method": "POST"})

    url = _data(redact_alarm_rule_secrets(rule))["url"]

    assert SECRET not in url
    assert url == f"https://{REDACTED}@receiver.example.test/hook"


def test_url_userinfo_token_without_password_is_redacted():
    url = _data(redact_alarm_rule_secrets(_rule({"url": f"https://{SECRET}@receiver.example.test/hook"})))["url"]

    assert url == f"https://{REDACTED}@receiver.example.test/hook"


def test_url_bare_query_token_fragment_and_path_params_are_redacted():
    rule = _rule({"url": f"https://receiver.example.test/hook;sig={SECRET}?{SECRET}#{SECRET}"})

    url = _data(redact_alarm_rule_secrets(rule))["url"]

    assert SECRET not in url
    assert url == f"https://receiver.example.test/hook;{REDACTED}?{REDACTED}=#{REDACTED}"


def test_url_without_secrets_is_unchanged():
    rule = _rule({"url": "https://receiver.example.test/api/hook/abc", "method": "POST"})

    assert _data(redact_alarm_rule_secrets(rule))["url"] == "https://receiver.example.test/api/hook/abc"


def test_header_values_are_redacted_and_names_kept():
    rule = _rule({"url": "https://receiver.example.test/hook", "headers": [{"name": "X-Hook-Key", "value": SECRET}]})

    headers = _data(redact_alarm_rule_secrets(rule))["headers"]

    assert headers == [{"name": "X-Hook-Key", "value": REDACTED}]


def test_basic_and_bearer_auth_secrets_are_redacted():
    basic = _rule(
        {"url": "https://receiver.example.test/hook", "auth": {"variant": "basic", "username": "u", "password": SECRET}}
    )
    bearer = _rule({"url": "https://receiver.example.test/hook", "auth": {"variant": "bearer", "token": SECRET}})

    for rule in (basic, bearer):
        assert SECRET not in repr(redact_alarm_rule_secrets(rule))


def test_slack_webhook_url_is_redacted_whole():
    rule = _rule(
        {"url": f"https://hooks.slack.com/services/T000/B000/{SECRET}"},
        action_id="protect:webhook.slack",
    )

    assert _data(redact_alarm_rule_secrets(rule))["url"] == REDACTED


def test_rule_list_wrapper_is_redacted_too():
    payload = {
        "success": True,
        "data": {"rules": [_rule({"url": f"https://r.example.test/h?key={SECRET}"})], "count": 1},
    }

    assert SECRET not in repr(redact_alarm_rule_secrets(payload))


def test_input_is_not_mutated():
    rule = _rule({"url": f"https://r.example.test/h?key={SECRET}", "headers": [{"name": "X", "value": SECRET}]})
    before = copy.deepcopy(rule)

    redact_alarm_rule_secrets(rule)

    assert rule == before


def test_disabled_redaction_returns_the_input_unchanged():
    rule = _rule({"url": f"https://r.example.test/h?key={SECRET}", "headers": [{"name": "X", "value": SECRET}]})

    assert redact_alarm_rule_secrets(rule, redact_sensitive=False) == rule


def test_non_webhook_fields_are_left_alone():
    rule = _rule({"is_critical": False, "receivers": ["ALL_ITEMS"]}, action_id="protect:notify")

    assert redact_alarm_rule_secrets(rule) == rule


def test_unparseable_url_is_redacted_whole_instead_of_failing_the_read():
    rule = _rule({"url": f"http://[bad/hook?key={SECRET}"})

    assert _data(redact_alarm_rule_secrets(rule))["url"] == REDACTED


def test_url_without_slashes_carrying_userinfo_is_redacted_whole():
    rule = _rule({"url": f"user:{SECRET}@receiver.example.test/hook"})

    assert _data(redact_alarm_rule_secrets(rule))["url"] == REDACTED

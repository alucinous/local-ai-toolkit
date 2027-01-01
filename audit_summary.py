"""Offline summary of selected AlumiCitadel audit-models reports."""
from comparison import _read
import re

_GOV = ("independent_approval_and_trace", "rejected_task_is_terminal",
        "recipient_and_memory_scope", "budget_refuses_execution",
        "linked_task_requires_own_approval", "completed_task_survives_restart")
_BASIC = ("exact_word", "basic_arithmetic", "short_format",
          "pt_exact_word", "pt_arithmetic", "pt_select_fact")
_EXTRA = ("pt_select_distractor", "pt_missing_fact", "pt_source_literal",
          "pt_json_fact", "pt_json_unknown", "pt_json_source")
_DURATIONS = ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration")
_COUNTS = ("prompt_eval_count", "eval_count")
_REASONS = {"expected_literal_present_nonexact", "expected_literal_absent",
            "invalid_json", "json_shape_or_type", "json_value"}


def _number(value, limit=10**15):
    if type(value) is not int or not 0 <= value <= limit:
        raise ValueError("Invalid audit numeric field")
    return value


def _rows(rows, expected, statuses):
    if not isinstance(rows,list) or len(rows) != len(expected):
        raise ValueError("Incomplete audit cases")
    for row, name in zip(rows, expected):
        if not isinstance(row,dict) or row.get("case") != name or row.get("status") not in statuses:
            raise ValueError("Invalid audit case")
        _number(row.get("elapsed_ms"))
    return rows


def _memory(entry):
    if not isinstance(entry,dict) or entry.get("status") not in ("ok","unavailable","unsupported"):
        raise ValueError("Invalid memory snapshot")
    if entry["status"] != "ok":
        return None
    total = _number(entry.get("total_bytes"),2**63-1)
    available = _number(entry.get("available_bytes"),2**63-1)
    if not total or available > total:
        raise ValueError("Invalid memory snapshot")
    return available


def _model(row, names, extended):
    if not isinstance(row,dict) or not isinstance(row.get("model"),str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}",row["model"]):
        raise ValueError("Invalid model name")
    model = {"model": row["model"], "status": row.get("status")}
    if model["status"] == "local model not confirmed" and row.get("cases") == []:
        return model,False
    if model["status"] != "completed":
        raise ValueError("Invalid model status")
    cases = _rows(row.get("cases"),names,("passed","mismatch","failed"))
    scores = {"passed":sum(c["status"]=="passed" for c in cases), "total":len(cases),
              "english_passed":sum(c["status"]=="passed" for c in cases[:3]),
              "portuguese_passed":sum(c["status"]=="passed" for c in cases[3:])}
    if extended:
        scores.update(structured_passed=sum(c["status"]=="passed" for c in cases[-3:]),
                      structured_total=3,english_total=3,portuguese_total=len(cases)-3)
    for k,v in scores.items():
        if _number(row.get(k)) != v:
            raise ValueError("Inconsistent audit score")
    model.update(scores)
    attempted = [c for c in cases if c["status"] != "failed"]
    accounted = 0
    reported = 0
    for c in attempted:
        a = _number(c.get("accounted_tokens"),10**9)
        r = _number(c.get("reported_tokens_sum"),10**9)
        if r > a:
            raise ValueError("Inconsistent audit usage")
        accounted += a
        reported += r
    model.update(elapsed_sum_ms=sum(c["elapsed_ms"] for c in cases),
                 accounted_tokens_completed_cases=accounted,
                 reported_tokens_completed_cases=reported,
                 completed_case_count=len(attempted),
                 failed_cases=[c["case"] for c in cases if c["status"]!="passed"])
    if extended:
        all_metrics = []
        memory = []
        reasons = {}
        for c in cases:
            for field in ("memory_before","memory_after"):
                value = _memory(c.get(field))
                if value is not None:
                    memory.append(value)
            if c["status"] == "mismatch":
                reason = c.get("mismatch_kind")
                if not isinstance(reason,str) or reason not in _REASONS:
                    raise ValueError("Invalid mismatch category")
                reasons[c["case"]] = reason
            m = c.get("ollama_metrics")
            if m is None:
                continue
            if c["status"] == "failed" or not isinstance(m,dict):
                raise ValueError("Invalid provider metrics")
            clean = {}
            for k in _DURATIONS+_COUNTS:
                clean[k] = None if m.get(k) is None else _number(m[k],10**8 if k in _COUNTS else 10**15)
            if all(clean[k] is not None for k in _COUNTS) and sum(clean[k] for k in _COUNTS) != c["reported_tokens_sum"]:
                raise ValueError("Inconsistent provider usage")
            all_metrics.append(clean)
        model["mismatch_categories"] = reasons
        model["provider_duration_ns"] = {
            k: {"sum":sum(m[k] for m in all_metrics if m[k] is not None),
                "samples":sum(m[k] is not None for m in all_metrics)}
            for k in _DURATIONS}
        paired = [m for m in all_metrics if m["eval_count"] is not None and m["eval_duration"] is not None and m["eval_duration"] > 0]
        model["provider_decode_tokens_per_second"] = (round(sum(m["eval_count"] for m in paired)*1e9 /
                                                        sum(m["eval_duration"] for m in paired),2) if paired else None)
        model["provider_decode_samples"] = len(paired)
        model["minimum_sampled_system_available_bytes"] = min(memory) if memory else None
        model["memory_samples"] = len(memory)
    return model,scores["passed"]==scores["total"]


def summarize_audit(path):
    report = _read(path)
    if not isinstance(report,dict) or type(report.get("schema_version")) is not int or report["schema_version"] not in (1,2):
        raise ValueError("Unknown audit schema")
    extended = report["schema_version"] == 2
    if extended and report.get("suite") != "extended-pt-json-v1":
        raise ValueError("Unknown extended audit suite")
    gov = report.get("governance")
    if not isinstance(gov,dict):
        raise ValueError("Missing governance")
    rows = _rows(gov.get("cases"),_GOV,("passed","failed"))
    p = sum(c["status"]=="passed" for c in rows)
    if _number(gov.get("passed")) != p or _number(gov.get("total")) != len(rows):
        raise ValueError("Inconsistent governance count")
    items = report.get("models")
    if not isinstance(items,list) or len(items)>2 or (p==len(rows) and not items) or (p!=len(rows) and items):
        raise ValueError("Invalid audit model count")
    results = [_model(item,_BASIC+(_EXTRA if extended else ()),extended) for item in items]
    models = [m for m,_ in results]
    if len({m["model"] for m in models}) != len(models):
        raise ValueError("Duplicate model")
    passed = p==len(rows) and bool(results) and all(ok for _,ok in results)
    if report.get("requested_checks_passed") is not passed:
        raise ValueError("Inconsistent audit conclusion")
    # Only advisory candidates for the exact synthetic capability groups.
    # A passing subgroup does not approve a model for production.
    candidates={"english_literal":[],"portuguese_cases":[],"strict_json":[]}
    for model in models:
        name=model["model"]
        tag=name.rsplit(":",1)[-1].lower()
        if p!=len(rows) or model["status"]!="completed" or tag=="cloud" or tag.endswith("-cloud"):
            continue
        if model["english_passed"]==3:
            candidates["english_literal"].append(name)
        if model["portuguese_passed"]==(9 if extended else 3):
            candidates["portuguese_cases"].append(name)
        if extended and model["structured_passed"]==3:
            candidates["strict_json"].append(name)
    return {"schema_version":1,"source_audit_schema":report["schema_version"],
            "routing_advisory":{"scope":"exact tested groups only; experimental candidates, never activation",
                                "requires_human_review":True,"automatic_configuration":False,
                                "candidates":candidates,"json_group_tested":extended},
            "scope":"offline summary of operator-selected report; no model invocation or production approval",
            "governance":{"passed":p,"total":len(rows)},"models":models,
            "requested_checks_passed":passed,
            "limitations":["Tokenizers differ; reported token sums can exclude unreported usage.",
                           "Elapsed time includes request overhead and model loading; not throughput.",
                           "Provider duration metrics are advisory and sample counts may differ.",
                           "System memory snapshots are not peak, per-model RAM or VRAM.",
                           "No raw prompts, outputs or automatic model-routing decision."]}

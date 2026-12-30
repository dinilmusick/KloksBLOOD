#!/usr/bin/env python3
"""Deterministic Ferna module split & refactor script for KloksBLOOD PR #5."""
from __future__ import annotations

import pathlib
import re
import sys
from typing import List, Tuple


def strip_line_code(line: str, in_str: bool) -> Tuple[str, bool]:
    out = []
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if not in_str and c == "/" and i + 1 < n and line[i + 1] == "/":
            break
        if c == '"' and (i == 0 or line[i - 1] != "\\"):
            in_str = not in_str
        elif not in_str:
            out.append(c)
        i += 1
    return "".join(out), in_str


def parse_top_level_items(text: str) -> Tuple[str, List[str]]:
    lines = text.splitlines()
    ns_line = ""
    ns_idx = -1
    for i, line in enumerate(lines):
        if re.match(r"^\s*namespace\s+[A-Za-z_][A-Za-z0-9_.]*\s*$", line):
            ns_line = line.strip()
            ns_idx = i
            break
    if ns_idx == -1:
        raise ValueError("No namespace declaration found")

    body = lines[ns_idx + 1 :]
    items: List[str] = []
    buf: List[str] = []
    depth = 0
    in_str = False
    in_item = False
    item_start_re = re.compile(
        r"^\s*(?:pub\s+|priv\s+)?(?:linear\s+)?"
        r"(?:struct|enum|trait|impl|fn|test|type|const)\b"
    )

    for line in body:
        stripped = line.strip()
        code, in_str = strip_line_code(line, in_str)
        opens = code.count("{")
        closes = code.count("}")

        if depth == 0 and not in_item:
            if stripped == "" or stripped.startswith("//") or stripped.startswith("@"):
                buf.append(line)
                continue
            if item_start_re.match(line):
                in_item = True
                buf.append(line)
                depth += opens - closes
                if depth == 0 and (
                    opens > 0
                    or (
                        not stripped.endswith("(")
                        and not stripped.endswith(",")
                        and not stripped.endswith("<")
                        and not stripped.endswith("{")
                        and "{" not in code
                        and re.match(r"^\s*(?:pub\s+|priv\s+)?(?:type|const)\b", line)
                    )
                ):
                    items.append("\n".join(buf).strip("\n"))
                    buf = []
                    in_item = False
                continue
            buf.append(line)
            depth += opens - closes
        else:
            buf.append(line)
            prev_depth = depth
            depth += opens - closes
            if depth == 0 and (prev_depth > 0 or (opens > 0 and closes > 0)):
                items.append("\n".join(buf).strip("\n"))
                buf = []
                in_item = False

    leftover = "\n".join(buf).strip("\n")
    if leftover.strip():
        if items:
            items[-1] = items[-1] + "\n\n" + leftover
        else:
            items.append(leftover)
    return ns_line, [it for it in items if it.strip()]


def delegate_large_impl(text: str, concrete_type: str, helper_prefix: str) -> str:
    lines = text.splitlines()
    target_re = re.compile(rf"^\s*impl\b.*?\bfor\s+{re.escape(concrete_type)}\b")
    start_idx = next((i for i, l in enumerate(lines) if target_re.match(l)), None)
    if start_idx is None:
        raise ValueError(f"Could not find impl for {concrete_type}")

    depth = 0
    in_str = False
    end_idx = None
    body_start_idx = None
    for i in range(start_idx, len(lines)):
        code, in_str = strip_line_code(lines[i], in_str)
        prev_d = depth
        depth += code.count("{") - code.count("}")
        if prev_d == 0 and depth > 0 and body_start_idx is None:
            body_start_idx = i + 1
        if body_start_idx is not None and depth == 0:
            end_idx = i
            break

    impl_header = lines[start_idx:body_start_idx]
    impl_body = lines[body_start_idx:end_idx]

    methods: List[List[str]] = []
    cur: List[str] = []
    m_depth = 0
    in_str = False
    for line in impl_body:
        code, in_str = strip_line_code(line, in_str)
        prev_d = m_depth
        m_depth += code.count("{") - code.count("}")
        if prev_d == 0 and not cur and line.strip() == "":
            continue
        cur.append(line)
        if m_depth == 0 and (prev_d > 0 or ("{" in code and "}" in code)):
            methods.append(cur)
            cur = []

    delegated_impl_lines = list(impl_header)
    helper_blocks: List[str] = []
    for m_lines in methods:
        sig_end = None
        in_str = False
        paren_d = 0
        for idx, ml in enumerate(m_lines):
            code, in_str = strip_line_code(ml, in_str)
            paren_d += code.count("(") - code.count(")")
            if paren_d == 0 and "{" in code:
                sig_end = idx
                break
        if sig_end is None or len(m_lines) <= 4:
            delegated_impl_lines.extend(m_lines)
            continue

        sig_lines = m_lines[: sig_end + 1]
        body_lines = m_lines[sig_end + 1 : -1]
        sig_text = "\n".join(sig_lines)
        m_name_match = re.search(r"\bfn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", sig_text)
        if not m_name_match:
            delegated_impl_lines.extend(m_lines)
            continue
        m_name = m_name_match.group(1)
        helper_name = f"{helper_prefix}_{m_name}"

        p_start = sig_text.index("(", m_name_match.start())
        p_d = 0
        p_end = -1
        for k in range(p_start, len(sig_text)):
            if sig_text[k] == "(":
                p_d += 1
            elif sig_text[k] == ")":
                p_d -= 1
                if p_d == 0:
                    p_end = k
                    break
        params_raw = sig_text[p_start + 1 : p_end]
        params = []
        cur_p = []
        br_d = 0
        for ch in params_raw:
            if ch in "(<[":
                br_d += 1
            elif ch in ")>]":
                br_d -= 1
            if ch == "," and br_d == 0:
                s = "".join(cur_p).strip()
                if s:
                    params.append(s)
                cur_p = []
            else:
                cur_p.append(ch)
        if "".join(cur_p).strip():
            params.append("".join(cur_p).strip())

        call_args = []
        for p in params:
            lhs = p.split(":", 1)[0].strip()
            parts = lhs.split()
            if len(parts) == 2 and parts[0] in ("mut", "move"):
                call_args.append(f"{parts[0]} {parts[1]}")
            else:
                call_args.append(parts[-1])

        has_fails = bool(re.search(r"\bfails\s*\{", sig_text[p_end:]))
        qmark = "?" if has_fails else ""
        compact_sig = re.sub(r"\s+", " ", sig_text.strip())
        delegated_impl_lines.append(
            f"    {compact_sig} {helper_name}({', '.join(call_args)}){qmark} }}"
        )

        helper_sig = re.sub(
            rf"\bfn\s+{re.escape(m_name)}\b",
            f"priv fn {helper_name}",
            sig_text,
            count=1,
        )
        helper_sig = re.sub(r"\bSelf\b", concrete_type, helper_sig)
        helper_sig_lines = [l[4:] if l.startswith("    ") else l for l in helper_sig.splitlines()]
        helper_body_lines = [
            re.sub(r"\bSelf\b", concrete_type, l[4:] if l.startswith("    ") else l)
            for l in body_lines
        ]
        helper_blocks.append("\n".join(helper_sig_lines + helper_body_lines + ["}"]))

    delegated_impl_lines.append("}")
    new_lines = lines[:start_idx] + ["\n\n".join(helper_blocks), ""] + delegated_impl_lines + lines[end_idx + 1 :]
    return "\n".join(new_lines) + "\n"


def split_file(path: pathlib.Path, max_lines: int = 178) -> List[pathlib.Path]:
    text = path.read_text(encoding="utf-8")
    if len(text.splitlines()) <= 200:
        return [path]
    ns_line, items = parse_top_level_items(text)
    chunks: List[List[str]] = []
    cur: List[str] = []
    cur_lines = 2
    for item in items:
        item_lines = len(item.splitlines())
        if cur and cur_lines + 1 + item_lines > max_lines:
            chunks.append(cur)
            cur = [item]
            cur_lines = 2 + item_lines
        else:
            cur_lines += (1 + item_lines) if cur else item_lines
            cur.append(item)
    if cur:
        chunks.append(cur)

    written: List[pathlib.Path] = []
    stem = path.stem
    for idx, ch in enumerate(chunks, 1):
        out_path = path if idx == 1 else path.with_name(f"{stem}_p{idx}.blood")
        out_path.write_text(ns_line + "\n\n" + "\n\n".join(ch) + "\n", encoding="utf-8")
        written.append(out_path)
    return written


def refactor_ferna_backends(root: pathlib.Path) -> None:
    p = root / "ferna_backends.blood"
    text = p.read_text(encoding="utf-8")
    text = text.replace("gw.auth_error_message.clone()", "gw.auth_error_message")

    marker = "    fn execute_workload(\n        mut gw: Self,\n        sub: FernaComputeSubmission,\n    ) -> FernaComputeResult fails { kloks_blood.ferna_contract.FernaError } {"
    idx = text.index(marker)
    impl_start = text.rindex("impl<", 0, idx)
    next_method = text.index("\n    fn cancel_workload(", idx)

    helpers = """priv fn build_karma_env_vars(sub: FernaComputeSubmission) -> Vec<kloks_blood.karma.KarmaEnvVar> {
    let env_list: Vec<kloks_blood.karma.KarmaEnvVar> = Vec.new()
    for i in 0u64..sub.env_vars.len() {
        env_list.push(kloks_blood.karma.KarmaEnvVar {
            key: sub.env_vars[i].key.clone()
            value: sub.env_vars[i].value.clone()
        })
    }
    env_list
}

priv fn build_karma_secret_refs(sub: FernaComputeSubmission) -> Vec<kloks_blood.karma_contract.KarmaSecretRef> {
    let sec_refs: Vec<kloks_blood.karma_contract.KarmaSecretRef> = Vec.new()
    for i in 0u64..sub.secret_refs.len() {
        sec_refs.push(kloks_blood.karma_contract.KarmaSecretRef {
            env_name: "FERNA_SECRET_${i}"
            credential_alias: sub.secret_refs[i].clone()
            required_scope: .None
        })
    }
    sec_refs
}

priv fn build_karma_expected_artifacts(
    sub: FernaComputeSubmission,
) -> Vec<kloks_blood.karma_contract.KarmaArtifactExpectation> {
    let expected_arts: Vec<kloks_blood.karma_contract.KarmaArtifactExpectation> = Vec.new()
    match sub.expected_artifact_name {
        .Some(aname) => {
            expected_arts.push(kloks_blood.karma_contract.KarmaArtifactExpectation {
                name: aname.clone()
                media_type: "application/gzip"
                max_bytes: 104857600u64
                required: true
            })
        }
        .None => {}
    }
    expected_arts
}

priv fn build_karma_submission(
    ferna_service_id: str,
    ferna_karma_token: str,
    sub: FernaComputeSubmission,
) -> kloks_blood.karma_contract.WorkloadSubmission {
    kloks_blood.karma_contract.WorkloadSubmission {
        auth: kloks_blood.karma_contract.KarmaCallerAuth {
            service_id: ferna_service_id.clone()
            owner_id: sub.owner_id.clone()
            auth_token: ferna_karma_token.clone()
        }
        idempotency_key: kloks_blood.ferna_storage.clone_opt_str(sub.idempotency_key)
        workload_kind: dev_op_to_karma_kind(sub.operation)
        runtime: sub.runtime.clone()
        entrypoint: sub.entrypoint.clone()
        source_code: kloks_blood.ferna_storage.clone_opt_str(sub.script_content)
        input_refs: Vec.new()
        resources: kloks_blood.karma_contract.KarmaResourceRequirements {
            cpu_millicores: 1000u64
            memory_mb: 1024u64
            disk_mb: 2048u64
            requires_gpu: false
            repo_scoped: sub.repo_scoped
            lightweight_edge: false
            requires_persistent_host: false
        }
        env_vars: build_karma_env_vars(sub)
        secret_refs: build_karma_secret_refs(sub)
        required_provider_scopes: Vec.new()
        expected_artifacts: build_karma_expected_artifacts(sub)
        timeout_ms: sub.timeout_ms
        async_preferred: false
        max_retries: sub.max_retries
        routing: kloks_blood.karma_contract.KarmaRoutingConstraints {
            preferred_provider: .None
            preferred_family: .None
            preferred_account_alias: .None
            excluded_providers: Vec.new()
            repo_owner: kloks_blood.ferna_storage.clone_opt_str(sub.repo_owner)
            repo_name: kloks_blood.ferna_storage.clone_opt_str(sub.repo_name)
            git_ref: kloks_blood.ferna_storage.clone_opt_str(sub.git_ref)
            workflow_id: .None
            project_ref: .None
            fmrl_explicit_approved: false
            fmrl_account_alias: .None
        }
    }
}

priv fn build_compute_result(
    move final_res: kloks_blood.karma_contract.KarmaExecutionResult,
) -> FernaComputeResult {
    let log_lines: Vec<str> = Vec.new()
    for i in 0u64..final_res.logs.len() {
        log_lines.push(kloks_blood.ferna_contract.redact_ferna_text(final_res.logs[i].message))
    }
    let succeeded = final_res.status == .Succeeded
    let cancelled = final_res.status == .Cancelled
    FernaComputeResult {
        karma_execution_id: final_res.execution_id.clone()
        succeeded: succeeded
        cancelled: cancelled
        exit_code: final_res.exit_code
        output_summary: kloks_blood.ferna_storage.clone_opt_str(final_res.output_summary)
        redacted_logs: move log_lines
        artifacts: move final_res.artifacts
        error_message: kloks_blood.ferna_storage.clone_opt_str(final_res.error_message)
        retryable: !succeeded && !cancelled
    }
}

"""
    new_exec = """    fn execute_workload(
        mut gw: Self,
        sub: FernaComputeSubmission,
    ) -> FernaComputeResult fails { kloks_blood.ferna_contract.FernaError } {
        let ksub = build_karma_submission(gw.ferna_service_id, gw.ferna_karma_token, sub)
        gw.execution_count = gw.execution_count + 1u64
        let submitted = try {
            gw.engine.submit_workload(ksub, sub.now_ms)?
        } catch {
            ke => fail kloks_blood.ferna_contract.FernaError.from_service(
                .KarmaExecutionFailed, "karma", ke.message, ke.retryable,
            )
        }
        let final_res = if !kloks_blood.karma_contract.KarmaLifecycleState.is_terminal(submitted.status) {
            try {
                let _ = gw.engine.worker_claim_and_execute(gw.worker_id.clone(), sub.now_ms + 25u64)?
                gw.engine.get_execution(submitted.execution_id.clone(), sub.owner_id.clone())?
            } catch {
                ke => fail kloks_blood.ferna_contract.FernaError.from_service(
                    .KarmaExecutionFailed, "karma", ke.message, ke.retryable,
                )
            }
        } else {
            move submitted
        }
        build_compute_result(move final_res)
    }
"""
    text = text[:impl_start] + helpers + text[impl_start:idx] + new_exec + text[next_method:]
    text = delegate_large_impl(text, "MockRepoGateway", "mock_repo")
    p.write_text(text, encoding="utf-8")


def refactor_execute_dev_task(root: pathlib.Path) -> None:
    p = root / "ferna_service.blood"
    text = p.read_text(encoding="utf-8")
    split_marker = "\n    task.karma_execution_id = .Some(compute_res.karma_execution_id.clone())"
    fn_start = text.index("pub fn FernaService.execute_dev_task<")
    m_idx = text.index(split_marker, fn_start)
    lines_after = text[m_idx:].splitlines(keepends=True)
    end_rel = 0
    for ln in lines_after:
        end_rel += len(ln)
        if ln == "}\n":
            break
    body_tail = text[m_idx : m_idx + end_rel]
    body_tail = body_tail.replace(".Some(proj.project_id),", ".Some(proj.project_id.clone()),")
    helper = (
        "\npriv fn finalize_dev_task_result<\n"
        "    S: kloks_blood.ferna_storage.FernaStore + std.Storable,\n"
        "    C: kloks_blood.ferna_backends.FernaComputeGateway + std.Storable,\n"
        "    G: kloks_blood.ferna_backends.FernaRepoGateway + std.Storable,\n"
        "    E: kloks_blood.ferna_backends.EnvironmentBackend + std.Storable,\n"
        ">(\n"
        "    mut svc: FernaService<S, C, G, E>,\n"
        "    move task_in: kloks_blood.ferna_contract.FernaTaskRecord,\n"
        "    req: kloks_blood.ferna_contract.DevTaskRequest,\n"
        "    proj: kloks_blood.ferna_contract.ProjectRecord,\n"
        "    compute_res: kloks_blood.ferna_backends.FernaComputeResult,\n"
        "    now_ms: u64,\n"
        ") -> kloks_blood.ferna_contract.FernaTaskRecord fails { kloks_blood.ferna_contract.FernaError } {\n"
        "    let task = move task_in"
        + body_tail
    )
    call = "\n    finalize_dev_task_result(mut svc, move task, req, proj, compute_res, now_ms)?\n}\n"
    text = text[:m_idx] + call + helper + text[m_idx + end_rel :]
    p.write_text(text, encoding="utf-8")


def main() -> None:
    root = pathlib.Path(sys.argv[1])
    refactor_ferna_backends(root)
    st = root / "ferna_storage.blood"
    st.write_text(delegate_large_impl(st.read_text(encoding="utf-8"), "InMemoryFernaStore", "mem_ferna_store"), encoding="utf-8")
    refactor_execute_dev_task(root)
    for name in [
        "ferna_contract.blood",
        "ferna_storage.blood",
        "ferna_backends.blood",
        "ferna_service.blood",
        "ferna_tests.blood",
    ]:
        res = split_file(root / name, max_lines=178)
        print(f"Split {name} -> {len(res)} files (max {max(len(x.read_text().splitlines()) for x in res)}L)")


if __name__ == "__main__":
    main()

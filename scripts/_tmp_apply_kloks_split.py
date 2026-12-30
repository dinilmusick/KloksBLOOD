#!/usr/bin/env python3
"""Deterministic KloksBLOOD module split & refactor script for PR #6."""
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


def extract_if_body(src: str, start_pos: int, if_hdr: str, next_hdr: str) -> Tuple[str, int, int]:
    a = src.index(if_hdr, start_pos)
    b = src.index(next_hdr, a)
    chunk = src[a:b].rstrip()
    lines = chunk.splitlines()
    assert lines[-1].strip() == "}", f"Expected closing brace before {next_hdr}, got: {lines[-1]!r}"
    inner = "\n".join(l[4:] if l.startswith("    ") else l for l in lines[1:-1])
    return inner, a, b


def refactor_pandora_tests(root: pathlib.Path) -> None:
    p = root / "pandora_tests.blood"
    t = p.read_text(encoding="utf-8")
    test_hdr = 'test "pandora enforces owner isolation, service auth, least privilege, expiry, and idempotency" {'
    marker = "    // Valid least-privilege request with idempotency key (TTL capped at 4000ms)"
    s = t.index(test_hdr)
    m = t.index(marker, s)
    setup_end = t.index("    // Bad auth token rejected", s)
    setup_body = t[s + len(test_hdr) : setup_end]
    new_t = (
        t[:m]
        + "}\n\n"
        + 'test "pandora enforces least privilege, grant isolation, expiry, and idempotency" {'
        + setup_body
        + t[m:]
    )
    p.write_text(new_t, encoding="utf-8")


def refactor_karma_adapters(root: pathlib.Path) -> None:
    p = root / "karma_adapters.blood"
    t = p.read_text(encoding="utf-8")

    disp_pos = t.index("pub fn dispatch_via_provider_service<")
    gh_b, gh_a, _ = extract_if_body(t, disp_pos, '    if canonical == "github" {', '    if canonical == "gitlab" {')
    gl_b, _, _ = extract_if_body(t, disp_pos, '    if canonical == "gitlab" {', '    if canonical == "cloudflare" {')
    cf_b, _, _ = extract_if_body(t, disp_pos, '    if canonical == "cloudflare" {', '    if canonical == "supabase" {')
    sb_b, _, sb_end = extract_if_body(t, disp_pos, '    if canonical == "supabase" {', '\n    fail kloks_blood.karma_contract.KarmaEngineError.new(\n        .UnsupportedOperation,\n        "Provider ${req.provider}')

    disp_helpers = f"""priv fn dispatch_github_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaDispatchRequest,
) -> KarmaDispatchOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{gh_b}
}}

priv fn dispatch_gitlab_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaDispatchRequest,
) -> KarmaDispatchOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{gl_b}
}}

priv fn dispatch_cloudflare_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaDispatchRequest,
) -> KarmaDispatchOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{cf_b}
}}

priv fn dispatch_supabase_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaDispatchRequest,
) -> KarmaDispatchOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{sb_b}
}}

"""
    disp_replace = """    if canonical == "github" {
        return dispatch_github_provider(move transport, move resolver, req)?
    }
    if canonical == "gitlab" {
        return dispatch_gitlab_provider(move transport, move resolver, req)?
    }
    if canonical == "cloudflare" {
        return dispatch_cloudflare_provider(move transport, move resolver, req)?
    }
    if canonical == "supabase" {
        return dispatch_supabase_provider(move transport, move resolver, req)?
    }
"""
    t = t[:disp_pos] + disp_helpers + t[disp_pos:gh_a] + disp_replace + t[sb_end:]

    poll_pos = t.index("pub fn poll_via_provider_service<")
    pgh_b, pgh_a, _ = extract_if_body(t, poll_pos, '    if canonical == "github" {', '    if canonical == "gitlab" {')
    pgl_b, _, pgl_end = extract_if_body(t, poll_pos, '    if canonical == "gitlab" {', '    if canonical == "cloudflare" || canonical == "supabase" {')

    poll_helpers = f"""priv fn poll_github_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaPollRequest,
) -> KarmaPollOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{pgh_b}
}}

priv fn poll_gitlab_provider<T: kloks_blood.provider_http.HttpTransport>(
    move transport: T,
    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,
    req: KarmaPollRequest,
) -> KarmaPollOutcome fails {{ kloks_blood.karma_contract.KarmaEngineError }} {{
{pgl_b}
}}

"""
    poll_replace = """    if canonical == "github" {
        return poll_github_provider(move transport, move resolver, req)?
    }
    if canonical == "gitlab" {
        return poll_gitlab_provider(move transport, move resolver, req)?
    }

"""
    t = t[:poll_pos] + poll_helpers + t[poll_pos:pgh_a] + poll_replace + t[pgl_end:]
    p.write_text(t, encoding="utf-8")


def refactor_provider_http(root: pathlib.Path) -> None:
    p = root / "provider_http.blood"
    t = p.read_text(encoding="utf-8")
    fn_start = t.index("pub fn ProviderClient.execute_url<")
    loop_start = t.index("    let max_attempts = if client.retry_policy.max_attempts == 0 {", fn_start)
    fn_end = t.index("\n}\n", loop_start) + 3
    loop_tail = t[loop_start:fn_end]
    helper = (
        "priv fn execute_url_retry_loop<T: HttpTransport, P: kloks_blood.provider_contract.PandoraCredentialResolver>(\n"
        "    mut client: ProviderClient<T, P>,\n"
        "    operation_id: str,\n"
        "    account_alias: str,\n"
        "    move account_id: str,\n"
        "    trace_id: str,\n"
        "    known_secret: Option<str>,\n"
        "    method: HttpMethod,\n"
        "    full_url: str,\n"
        "    headers: Vec<HttpHeader>,\n"
        "    body: Option<str>,\n"
        "    idempotency_key: Option<str>,\n"
        "    now_ms: u64,\n"
        ") -> HttpExecutionResult fails { kloks_blood.provider_contract.ProviderError } {\n"
        + loop_tail
        + "\n"
    )
    call = (
        "    execute_url_retry_loop(\n"
        "        mut client, operation_id, account_alias, move account_id, trace_id, known_secret,\n"
        "        method, full_url, headers, body, idempotency_key, now_ms,\n"
        "    )?\n}\n"
    )
    t = t[:fn_start] + helper + t[fn_start:loop_start] + call + t[fn_end:]
    p.write_text(t, encoding="utf-8")


def refactor_pandora_service(root: pathlib.Path) -> None:
    p = root / "pandora_service.blood"
    t = p.read_text(encoding="utf-8")
    fn_start = t.index("pub fn PandoraService.request_account_access<")
    step4 = t.index("    // Step 4: Resolve an eligible account", fn_start)
    step6 = t.index("    // Step 6: Compute least-privilege TTL", step4)
    fn_end = t.index("\n}\n", step6) + 3

    body_step4_5 = t[step4:step6]
    body_step6_7 = t[step6:fn_end]

    helper_6_7 = (
        "priv fn issue_scoped_access_grant<\n"
        "    S: kloks_blood.pandora_storage.PandoraStore,\n"
        "    K: kloks_blood.pandora_storage.KeyManagementService,\n"
        "    C: kloks_blood.pandora_storage.VaultCipher,\n"
        ">(\n"
        "    mut svc: PandoraService<S, K, C>,\n"
        "    req: kloks_blood.pandora_contract.AccountAccessRequest,\n"
        "    principal: kloks_blood.pandora_contract.ServicePrincipal,\n"
        "    provider_id: str,\n"
        "    req_scopes: Vec<str>,\n"
        "    move account: kloks_blood.pandora_contract.ProviderAccountRecord,\n"
        "    cred: kloks_blood.pandora_contract.StoredCredentialRecord,\n"
        "    now_ms: u64,\n"
        ") -> kloks_blood.pandora_contract.AccountAccessResult fails { kloks_blood.pandora_contract.PandoraError } {\n"
        + body_step6_7
        + "\n"
    )
    helper_4_5 = (
        "priv fn resolve_account_and_issue_grant<\n"
        "    S: kloks_blood.pandora_storage.PandoraStore,\n"
        "    K: kloks_blood.pandora_storage.KeyManagementService,\n"
        "    C: kloks_blood.pandora_storage.VaultCipher,\n"
        ">(\n"
        "    mut svc: PandoraService<S, K, C>,\n"
        "    req: kloks_blood.pandora_contract.AccountAccessRequest,\n"
        "    principal: kloks_blood.pandora_contract.ServicePrincipal,\n"
        "    provider_id: str,\n"
        "    req_scopes: Vec<str>,\n"
        "    now_ms: u64,\n"
        ") -> kloks_blood.pandora_contract.AccountAccessResult fails { kloks_blood.pandora_contract.PandoraError } {\n"
        + body_step4_5
        + "    issue_scoped_access_grant(mut svc, req, principal, provider_id, req_scopes, move account, cred, now_ms)?\n}\n\n"
    )
    call_4_5 = "    resolve_account_and_issue_grant(mut svc, req, principal, provider_id, req.required_scopes, now_ms)?\n}\n"
    t = t[:fn_start] + helper_6_7 + helper_4_5 + t[fn_start:step4] + call_4_5 + t[fn_end:]
    p.write_text(t, encoding="utf-8")


def refactor_karma_engine(root: pathlib.Path) -> None:
    p = root / "karma_engine.blood"
    t = p.read_text(encoding="utf-8")

    # 1. Split submit_workload at // 6. Build durable execution record
    sub_start = t.index("pub fn KarmaEngine.submit_workload<")
    step6 = t.index("    // 6. Build durable execution record (Accepted -> Queued) and publish queue event", sub_start)
    sub_end = t.index("\n}\n", step6) + 3
    sub_tail = t[step6:sub_end]

    sub_helper = (
        "priv fn persist_and_dispatch_execution<\n"
        "    S: kloks_blood.karma_storage.KarmaStore,\n"
        "    PS: kloks_blood.pandora_storage.PandoraStore,\n"
        "    PK: kloks_blood.pandora_storage.KeyManagementService,\n"
        "    PC: kloks_blood.pandora_storage.VaultCipher,\n"
        "    D: kloks_blood.karma_adapters.KarmaProviderDispatcher,\n"
        ">(\n"
        "    mut engine: KarmaEngine<S, PS, PK, PC, D>,\n"
        "    sub: kloks_blood.karma_contract.WorkloadSubmission,\n"
        "    exec_id: str,\n"
        "    move decision_id: str,\n"
        "    chosen: kloks_blood.karma_contract.KarmaResourceCandidate,\n"
        "    picked: kloks_blood.gravity.MagniScoredItem,\n"
        "    grav_res: kloks_blood.gravity.GravityRouteResult,\n"
        "    effective_timeout_ms: u64,\n"
        "    grant: kloks_blood.pandora_contract.ScopedAccessGrant,\n"
        "    now_ms: u64,\n"
        ") -> kloks_blood.karma_contract.KarmaExecutionResult fails { kloks_blood.karma_contract.KarmaEngineError } {\n"
        + sub_tail
        + "\n"
    )
    sub_call = (
        "    persist_and_dispatch_execution(\n"
        "        mut engine, sub, exec_id, move decision_id, chosen, picked, grav_res, effective_timeout_ms, grant, now_ms,\n"
        "    )?\n}\n"
    )
    t = t[:sub_start] + sub_helper + t[sub_start:step6] + sub_call + t[sub_end:]

    # 2. Split worker_claim_and_execute at // Dispatch to provider service / adapter
    w_start = t.index("pub fn KarmaEngine.worker_claim_and_execute<")
    disp_m = t.index("    // Dispatch to provider service / adapter", w_start)
    w_end = t.index("\n}\n", disp_m) + 3
    w_tail = t[disp_m:w_end]

    w_helper = (
        "priv fn dispatch_and_finalize_claimed<\n"
        "    S: kloks_blood.karma_storage.KarmaStore,\n"
        "    PS: kloks_blood.pandora_storage.PandoraStore,\n"
        "    PK: kloks_blood.pandora_storage.KeyManagementService,\n"
        "    PC: kloks_blood.pandora_storage.VaultCipher,\n"
        "    D: kloks_blood.karma_adapters.KarmaProviderDispatcher,\n"
        ">(\n"
        "    mut engine: KarmaEngine<S, PS, PK, PC, D>,\n"
        "    worker_id: str,\n"
        "    worker_idx: u64,\n"
        "    move rec_in: kloks_blood.karma_contract.KarmaExecutionRecord,\n"
        "    move evt_in: kloks_blood.karma_contract.KarmaQueueEvent,\n"
        "    payload: StoredExecutionPayload,\n"
        "    dispatch_req: kloks_blood.karma_adapters.KarmaDispatchRequest,\n"
        "    move resolver: kloks_blood.pandora_service.PandoraSingleGrantResolver,\n"
        "    now_ms: u64,\n"
        ") -> Option<kloks_blood.karma_contract.KarmaExecutionResult> fails { kloks_blood.karma_contract.KarmaEngineError } {\n"
        "    let rec = move rec_in\n"
        "    let evt = move evt_in\n"
        + w_tail
        + "\n"
    )
    w_call = (
        "    dispatch_and_finalize_claimed(\n"
        "        mut engine, worker_id, worker_idx, move rec, move evt, payload, dispatch_req, move resolver, now_ms,\n"
        "    )?\n}\n"
    )
    t = t[:w_start] + w_helper + t[w_start:disp_m] + w_call + t[w_end:]
    p.write_text(t, encoding="utf-8")


def main() -> None:
    root = pathlib.Path(sys.argv[1])
    for fname, typ, pref in [
        ("karma_storage.blood", "InMemoryKarmaStore", "mem_karma_store"),
        ("pandora_storage.blood", "MemoryPandoraStore", "mem_pandora_store"),
    ]:
        fp = root / fname
        fp.write_text(delegate_large_impl(fp.read_text(encoding="utf-8"), typ, pref), encoding="utf-8")

    refactor_pandora_tests(root)
    refactor_karma_adapters(root)
    refactor_provider_http(root)
    refactor_pandora_service(root)
    refactor_karma_engine(root)

    # Promote cross-file priv methods on types so split files resolve dot calls
    for p in sorted(root.glob("*.blood")):
        t = p.read_text(encoding="utf-8")
        nt = re.sub(r"^priv fn ([A-Z][A-Za-z0-9_]*\.)", r"pub fn \1", t, flags=re.MULTILINE)
        if nt != t:
            p.write_text(nt, encoding="utf-8")

    oversized = [p for p in sorted(root.glob("*.blood")) if len(p.read_text(encoding="utf-8").splitlines()) > 200]
    for p in oversized:
        res = split_file(p, max_lines=178)
        mx = max(len(x.read_text(encoding="utf-8").splitlines()) for x in res)
        print(f"Split {p.name} -> {len(res)} files (max {mx}L)")


if __name__ == "__main__":
    main()

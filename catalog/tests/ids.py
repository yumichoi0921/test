"""ID 검사의 공통 로직 — 기능 ID · 테스트 ID가 형식 · 중복 · 매핑과 테스트 주석 사이에서 어긋나지 않는지 본다.

기준: CLAUDE.md 「이름 규칙」의 「ID 규칙」, 매핑 notes/FEATURE_MAP.md. 이 파일은 테스트가 아니라 부품이다
(catalog/tests/test_2_ids.py · reservations/tests/test_3_ids.py가 쓴다). 각 함수는 어긋난 곳을 설명하는 문장 목록을 돌려주고,
목록이 비어 있으면 어긋남이 없다.

테스트 바로 위 주석은 모든 문제(문제 1 · 공통 포함)가 같은 두 줄이다.

    # 기능: 기능 이름 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 입력 → 정답

문제 번호 0은 「공통」(업무 규칙이 없는 화면 열림 테스트, catalog/tests/test_smoke.py)이다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # app 폴더(앱 복사본에서도 같은 상대 위치)
MAP_FILE = ROOT / "notes" / "FEATURE_MAP.md"
APPS = ("catalog", "reservations")
DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
PROBLEMS = (0, 1, 2, 3)  # 0 = 공통
COMMON_FILES = ("catalog/tests/test_smoke.py",)

FEATURE_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
TEST_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
ANY_FEATURE_ID = re.compile(r"F-[A-Z]+-\d+")
ANY_TEST_ID = re.compile(r"T-[A-Z]+-\d+-[A-Z]+-\d+")
TEST_PIECE = re.compile(r"^(\S+)\s*→\s*`?(\w+)`?\s*\((.+)\)$")  # 테스트 ID → 이름 (경우 → 정답)
PROBLEM_REF = re.compile(r"^(\d+)\s*·\s*\S+")
FEATURE_LINE = re.compile(r"^#\s*기능:\s*(.+?)\s*\(([^()]+)\)\s*·\s*(F-\S+)\s*·\s*(T-\S+)$")


def _cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_ref(ref):
    """검증 기준 번호 칸 → 문제 번호. 「1 · R4」는 1, 「공통」은 0, 읽을 수 없으면 None."""
    if ref.strip() == "공통":
        return 0
    found = PROBLEM_REF.match(ref.strip())
    return int(found.group(1)) if found else None


def ref_code(ref):
    """「1 · R4」 → 「R4」, 「공통」 → 「공통」. 테스트 주석의 (번호)와 맞춰 본다."""
    return ref.split("·")[-1].strip()


def parse_map(text):
    """「## 기능 매핑」 표의 행을 읽는다.

    행마다 {id, name, code, ref, problem, tests: [(테스트 ID, 이름, 경우 → 정답)], bad_tests: [읽지 못한 조각]}.
    테스트 칸은 `테스트 ID → 이름 (경우 → 정답)`을 <br>로 이어 쓴다. 빈 칸(테스트를 만들기 전)은 테스트가 없는 행이다.
    """
    rows, in_table = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            in_table = line.strip() == "## 기능 매핑"
            continue
        if not in_table or not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) != 5 or cells[0] == "기능 ID" or set(cells[0]) <= {"-", ":", " "}:
            continue
        fid, name, code, tests_cell, ref = cells
        tests, bad = [], []
        for piece in filter(None, (p.strip() for p in re.split(r"<br\s*/?>", tests_cell))):
            match = TEST_PIECE.match(piece)
            (tests if match else bad).append(match.groups() if match else piece)
        rows.append({"id": fid, "name": name, "code": code, "ref": ref, "problem": parse_ref(ref), "tests": tests, "bad_tests": bad})
    return rows


def read_map(path=MAP_FILE):
    return parse_map(path.read_text(encoding="utf-8"))


def find_test_functions(problem, root=ROOT):
    """문제의 테스트 파일에서 [(파일 이름, 줄, 함수 이름, 바로 위 주석 줄 목록)].

    문제 1~3은 <앱>/tests/test_N_*.py(ID 검사 파일 test_N_ids.py는 뺀다), 0(공통)은 COMMON_FILES다.
    주석 줄 목록 = 함수 바로 위에 이어진 # 줄들(맨 앞 # 포함, 위에서 아래 순서). 없으면 빈 목록.
    """
    if problem == 0:
        files = [root / path for path in COMMON_FILES if (root / path).exists()]
    else:
        files = [f for app in APPS for f in sorted((root / app / "tests").glob(f"test_{problem}_*.py")) if f.stem != f"test_{problem}_ids"]
    found = []
    for file in files:
        lines = file.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            match = re.match(r"\s*def (test_\w+)\(", line)
            if not match:
                continue
            block, i = [], number - 2
            while i >= 0 and lines[i].strip().startswith("#"):
                block.insert(0, lines[i].strip())
                i -= 1
            found.append((file.name, number, match.group(1), block))
    return found


def all_test_functions(root=ROOT):
    return [item for problem in PROBLEMS for item in find_test_functions(problem, root)]


def format_errors(rows):
    """ID 형식(F-{DOMAIN}-NNN · T-{DOMAIN}-NNN-{TYPE}-NNN), 테스트 ID가 자기 기능과 같은 도메인 · 번호인지, 칸을 읽을 수 있는지."""
    errors = []
    for row in rows:
        feature = FEATURE_ID.match(row["id"])
        if not feature:
            errors.append(f"기능 ID 형식이 아니다: {row['id']} (F-{{DOMAIN}}-NNN, DOMAIN은 {' · '.join(DOMAINS)})")
        if row["problem"] is None:
            errors.append(f"{row['id']}: 검증 기준 번호 칸을 읽을 수 없다: 「{row['ref']}」 (「문제 번호 · 번호」 예: 1 · R1, 또는 「공통」)")
        for piece in row["bad_tests"]:
            errors.append(f"{row['id']}: 테스트 칸을 읽을 수 없다: 「{piece}」 (「테스트 ID → 이름 (경우 → 정답)」을 <br>로 잇는다)")
        for tid, _, case in row["tests"]:
            test = TEST_ID.match(tid)
            if not test:
                errors.append(f"테스트 ID 형식이 아니다: {tid} (T-{{DOMAIN}}-NNN-{{TYPE}}-NNN, TYPE은 {' · '.join(TYPES)})")
            elif feature and (test.group(1), test.group(2)) != feature.groups():
                errors.append(f"{tid}: 앞의 도메인 · 번호가 그 행의 기능 {row['id']}와 다르다")
            if "→" not in case:
                errors.append(f"{tid}: 괄호 안이 「경우 → 정답」 꼴이 아니다 → {case}")
    return errors


def duplicate_errors(rows, functions=None):
    """매핑 안의 기능 ID · 테스트 ID 중복, 그리고 테스트 주석 안의 테스트 ID 중복. functions 생략 시 모든 테스트 파일을 읽는다."""
    errors, seen_features, seen_tests = [], set(), {}
    for row in rows:
        if row["id"] in seen_features:
            errors.append(f"기능 ID가 중복이다: {row['id']}")
        seen_features.add(row["id"])
        for tid, name, _ in row["tests"]:
            if tid in seen_tests:
                errors.append(f"테스트 ID가 중복이다: {tid} ({seen_tests[tid]} · {name})")
            seen_tests[tid] = name
    owner = {}
    for file, number, func, block in (all_test_functions() if functions is None else functions):
        for line in block:
            if not line.startswith("# 기능:"):
                continue
            for tid in ANY_TEST_ID.findall(line):
                if tid in owner:
                    errors.append(f"테스트 주석의 ID가 중복이다: {tid} ({owner[tid]} · {file}:{number} {func})")
                owner[tid] = f"{file}:{number} {func}"
    return errors


def comment_errors(rows, problem, functions=None, keep_lines=None):
    """매핑 · 테스트 함수 이름 · 테스트 주석이 서로 맞는가(문제 1 · 2 · 3 · 공통 모두 같은 기준).

    1) 매핑의 테스트마다 그 이름의 테스트 함수가 있다.
    2) 테스트 함수마다 바로 위 주석이 두 줄 다 있다:
       「# 기능: 기능 이름 (번호) · F-… · T-…」 — 두 ID가 매핑과 같은 행 · 같은 함수 이름 · 같은 번호이고,
       「# 경우: 입력 → 정답」 — 비어 있지 않고 「→」가 있으며, 매핑의 「(경우 → 정답)」과 같은 글이다(공백 차이는 무시).
    3) 체크리스트(notes/keep-N.md)에 적힌 기능 ID가 매핑에 있다(그 문제의 행이 매핑에 하나라도 있을 때부터).
    테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 1)에서 건너뛴다.
    """
    errors = []
    functions = find_test_functions(problem) if functions is None else functions
    names = {func for _, _, func, _ in functions}
    mapped = {tid: (row, name, case) for row in rows for tid, name, case in row["tests"]}

    for row in rows:
        if row["problem"] != problem:
            continue
        for tid, name, _ in row["tests"]:
            if name not in names:
                errors.append(f"{tid} → {name}: 테스트 파일에 그 이름의 테스트가 없다 (기능 {row['id']})")

    for file, number, func, block in functions:
        where = f"{file}:{number} {func}"
        feature_lines = [line for line in block if line.startswith("# 기능:")]
        case_lines = [line for line in block if line.startswith("# 경우:")]
        if not feature_lines:
            errors.append(f"{where}: 바로 위에 「# 기능: 기능 이름 (번호) · F-… · T-…」 주석이 없다")
        else:
            match = FEATURE_LINE.match(feature_lines[0])
            if not match:
                errors.append(f"{where}: 「# 기능:」 줄이 「기능 이름 (번호) · F-… · T-…」 꼴이 아니다 → {feature_lines[0]}")
            else:
                _, code, fid, tid = match.groups()
                if tid not in mapped:
                    errors.append(f"{where}: 주석의 {tid}가 매핑에 없다")
                else:
                    row, name, map_case = mapped[tid]
                    if name != func:
                        errors.append(f"{where}: 주석의 {tid}는 매핑에서 {name}의 ID다")
                    if row["id"] != fid:
                        errors.append(f"{where}: 주석의 {fid}가 매핑({tid}의 기능 {row['id']})과 다르다")
                    if row["problem"] != problem:
                        errors.append(f"{where}: 매핑에서 {tid}는 다른 문제({row['ref']})의 테스트다")
                    if ref_code(row["ref"]) != code:
                        errors.append(f"{where}: 주석의 ({code})가 매핑의 검증 기준 번호({row['ref']})와 다르다")
        if not case_lines:
            errors.append(f"{where}: 바로 위에 「# 경우: 입력 → 정답」 주석이 없다")
        elif "→" not in case_lines[0] or not case_lines[0].split(":", 1)[1].strip():
            errors.append(f"{where}: 「# 경우:」 줄이 비었거나 「→」가 없다 → {case_lines[0]}")
        elif feature_lines and (match := FEATURE_LINE.match(feature_lines[0])) and match.group(4) in mapped:
            comment_case = " ".join(case_lines[0].split(":", 1)[1].split())
            if comment_case != " ".join(mapped[match.group(4)][2].split()):
                errors.append(f"{where}: 「# 경우:」 글이 매핑의 「경우 → 정답」과 다르다 → 주석: {comment_case} / 매핑: {mapped[match.group(4)][2]}")

    if keep_lines is None:
        keep = ROOT / "notes" / f"keep-{problem}.md"
        keep_lines = keep.read_text(encoding="utf-8").splitlines() if keep.exists() and problem else []
    if any(row["problem"] == problem for row in rows):  # 그 문제를 매핑하기 전에는 건너뛴다
        known = {row["id"] for row in rows}
        for number, line in enumerate(keep_lines, 1):
            for fid in ANY_FEATURE_ID.findall(line):
                if fid not in known:
                    errors.append(f"notes/keep-{problem}.md:{number}: {fid}가 매핑에 없다")
    return errors

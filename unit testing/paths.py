"""Replay on an in-memory diagnostic copy only, after saving unmodified coverage."""

import ast, inspect, textwrap, json
from fractions import Fraction


def independent(vectors):
    pivots = {}
    ids = []
    for case, values in vectors:
        v = list(map(Fraction, values))
        for i in range(len(v)):
            if not v[i]:
                continue
            if i not in pivots:
                pivots[i] = [a / v[i] for a in v]
                ids.append(case)
                break
            v = [a - v[i] * b for a, b in zip(v, pivots[i])]
    return ids


def audit(ba, tr, otp, rows, actual, R):
    result = {}
    original = json.loads((R / "arcs.json").read_text())
    for obj, name, key in [
        (ba.ProfileUpdate, "normalize_full_name", "name"),
        (tr, "validate_source", "source"),
        (otp, "verify_otp", "verify"),
    ]:
        fn = getattr(obj, name)
        src, start = inspect.getsourcelines(fn)
        tree = ast.parse(textwrap.dedent("".join(src)))
        node = tree.body[0]
        node.decorator_list = []
        points = {}
        trace = {}

        def mark(tag, value):
            trace[tag] = int(bool(value))
            return value

        def hook(tag, e):
            points[tag] = [start + e.lineno - 1, ast.unparse(e)]
            return ast.copy_location(
                ast.Call(ast.Name("_observe", ast.Load()), [ast.Constant(tag), e], []),
                e,
            )

        decisions = sorted(
            (n for n in ast.walk(node) if isinstance(n, ast.If)), key=lambda n: n.lineno
        )
        for j, n in enumerate(decisions, 1):
            t = n.test
            expr = ast.unparse(t)
            if isinstance(t, ast.BoolOp):
                t.values = [hook(f"C{j}.{k}", v) for k, v in enumerate(t.values, 1)]
            else:
                t = hook(f"C{j}.1", t)
            n.test = hook("D" + str(j), t)
            points["D" + str(j)][1] = expr
        env = {**fn.__globals__, "_observe": mark}
        exec(compile(ast.fix_missing_locations(tree), "<trace>", "exec"), env)
        logs = {}
        for case, op, x, y in rows:
            if op != key:
                continue
            trace = {}
            if key == "name":
                try:
                    got = str(env[name](obj, None if x == "null" else x))
                except ValueError:
                    got = "invalid"
            else:
                from types import FunctionType

                fn.__globals__["_observe"] = mark
                wrapped = FunctionType(
                    env[name].__code__, fn.__globals__, name, fn.__defaults__
                )
                wrapped.__kwdefaults__ = fn.__kwdefaults__
                setattr(obj, name, wrapped)
                try:
                    got = actual(op, x)
                finally:
                    setattr(obj, name, fn)
            if got != y:
                raise ValueError("Trace mismatch " + case)
            # Cross-check each observed outcome against coverage.py on production code.
            for j, condition in enumerate(decisions, 1):
                tag = "D" + str(j)
                if tag not in trace:
                    continue
                line = points[tag][0]
                true_line = start + condition.body[0].lineno - 1
                observed = [
                    dst == true_line for src, dst in original[case] if src == line
                ]
                if observed != [bool(trace[tag])]:
                    raise ValueError(f"Original arc mismatch {case} {tag} {observed}")
            logs[case] = trace
        ds = [k for k in points if k.startswith("D")]
        ids = independent(
            [(case, [1] + [int(t.get(k) == 1) for k in ds]) for case, t in logs.items()]
        )
        baseline = independent(
            [
                (case, [1] + [int(t.get(k) == 1) for k in ds])
                for case, t in logs.items()
                if case != "UT-OTP-033"
            ]
        )
        result[name] = dict(
            points=points, logs=logs, basis=ids, isolated_basis=baseline, V=len(ds) + 1
        )
    (R / "paths.json").write_text(json.dumps(result, indent=2))
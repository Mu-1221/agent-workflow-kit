def decide(idle, busy, paused, used, elapsed):
    def valid_count(x):
        return type(x) is int and x >= 0

    if not (
        valid_count(idle)
        and type(busy) is bool
        and type(paused) is bool
        and valid_count(used)
        and (elapsed is None or valid_count(elapsed))
    ):
        return "invalid"
    if paused:
        return "paused"
    if busy:
        return "busy"
    if idle < 1200:
        return "active"
    if used >= 2:
        return "quota"
    if elapsed is not None and elapsed < 14400:
        return "cooldown"
    return "run"


def audit(rows):
    data = {}
    for wid, round_no, status in rows:
        item = data.get(wid)
        if item is None:
            item = [set(), 0, 0, False, False]
            data[wid] = item

        seen, max_round, distinct_count, duplicate, pending = item

        if round_no in seen:
            item[3] = True
        else:
            seen.add(round_no)
            item[2] = distinct_count + 1
            if round_no > max_round:
                item[1] = round_no

        if status == "pending":
            item[4] = True

    result = {}
    for wid, item in data.items():
        codes = []
        if item[3]:
            codes.append("duplicate")
        if item[2] != item[1]:
            codes.append("gap")
        if item[4]:
            codes.append("unknown")
        if codes:
            codes.sort()
            result[wid] = codes

    return result

def choose(rows):
    seen, out = set(), []
    for topic, action, body in rows:
        if topic in seen:
            continue
        seen.add(topic)
        text = body.strip()
        if action in ("起意", "续想") and text:
            out.append((topic, text[:360]))
            if len(out) == 2:
                break
    return out

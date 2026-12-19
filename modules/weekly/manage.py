import json

from flask import g, request, abort

COLORS = {"": "Automatic", "#ffb49c":"Peach", "#dfc5fa":"Lavender", "#99e1c6":"Mint",
          "#abcffa":"Blue", "#ffe399":"Yellow"}


def save_plan(db, goal, previous=None):
    fields = request.form.getlist("plan")
    if len(fields) > 3:
        abort(400)
    actions = list(dict.fromkeys(s.strip() for s in fields if s.strip()))
    if any(len(s) > 120 or "\x00" in s for s in actions):
        abort(400)
    if actions:
        db.execute("""INSERT INTO goal_plans(goal,actions) VALUES(?,?)
                      ON CONFLICT(goal) DO UPDATE SET actions=excluded.actions""",
                   (goal, json.dumps(actions)))
    elif fields and previous == goal:
        db.execute("DELETE FROM goal_plans WHERE goal=?", (goal,))
    elif not fields and previous and goal != previous:
        copy_plan(db, previous, goal)


def copy_plan(db, old, new):
    db.execute("INSERT INTO goal_plans(goal,actions) SELECT ?,actions FROM goal_plans WHERE goal=?", (new, old))


def manage(db, action, week, amount):
    start = str(week)
    row = db.execute("""SELECT a.*, s.weekdays FROM goals a LEFT JOIN schedules s ON s.goal=a.id
                        WHERE a.id=? AND a.owner=? AND a.until_day IS NULL""",
                     (request.form["id"], g.uid)).fetchone()
    if not row or bool(row["archived"]) != (action == "restore"):
        abort(404)
    key = row["id"]
    if action == "restore":
        if row["archived"] == start:
            db.execute("UPDATE goals SET archived=NULL WHERE id=?", (key,))
            return
        # Keep the gap between archiving and restoring.
        db.execute("UPDATE goals SET until_day=archived,archived=NULL WHERE id=?", (key,))
        new_id = db.execute("""INSERT INTO goals(owner,name,unit,target,start,repeats,color,position)
                           VALUES(?,?,?,?,?,?,?,?) RETURNING id""",
                           (g.uid,row["name"],row["unit"],row["target"],start,row["repeats"],
                            row["color"],row["position"])).fetchone()[0]
        if row["weekdays"]:
            db.execute("INSERT INTO schedules VALUES(?,?)",(new_id,row["weekdays"]))
        copy_plan(db, key, new_id)
        return
    if not row["repeats"] and row["start"] != start:
        abort(400)
    if action == "archive":
        db.execute("UPDATE goals SET archived=? WHERE id=?", (start,key))
        return
    if action in ("up","down"):
        ids = [r[0] for r in db.execute("""SELECT id FROM goals WHERE owner=? AND archived IS NULL
                      AND until_day IS NULL AND (repeats=1 OR start=?) ORDER BY position,id""",(g.uid,start))]
        i = ids.index(key)
        j = i + (1 if action == "down" else -1)
        if 0 <= j < len(ids):
            ids[i],ids[j] = ids[j],ids[i]
            for index, goal_id in enumerate(ids):
                db.execute("UPDATE goals SET position=? WHERE id=?", (index,goal_id))
        return
    name = request.form["name"].strip()
    color = request.form["color"]
    if not 1 <= len(name) <= 60 or color not in COLORS:
        abort(400)
    target = amount("target",row["unit"],bool(row["weekdays"]))
    repeat = int("repeat" in request.form)
    if row["start"] < start:
        db.execute("UPDATE goals SET until_day=? WHERE id=?", (start,key))
        new_id = db.execute("""INSERT INTO goals(owner,name,unit,target,start,repeats,color,position)
                           VALUES(?,?,?,?,?,?,?,?) RETURNING id""",
                           (g.uid,name,row["unit"],target,start,repeat,color,row["position"])).fetchone()[0]
        if row["weekdays"]:
            db.execute("INSERT INTO schedules VALUES(?,?)",(new_id,row["weekdays"]))
        db.execute("UPDATE weekly_logs SET goal=? WHERE goal=? AND day>=?", (new_id,key,start))
    else:
        db.execute("UPDATE goals SET name=?,target=?,color=?,repeats=? WHERE id=?",
                   (name,target,color,repeat,key))
    save_plan(db, new_id if row["start"] < start else key, key)

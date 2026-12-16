from flask import abort, g, request

COLORS = {"#ffb49c":"Peach", "#dfc5fa":"Lavender", "#99e1c6":"Mint", "#abcffa":"Blue",
          "#ffe399":"Yellow", "#f9b8d1":"Pink", "#ef9088":"Coral", "#b8dedf":"Aqua"}


def manage(db):
    action = request.form.get("action")
    dot_id = request.form.get("id",type=int)
    if action in ("create","edit"):
        name, color = request.form.get("name","").strip(), request.form.get("color")
        if not 1 <= len(name) <= 60 or color not in COLORS:
            abort(400,"Enter a name and select a color.")
        if db.execute("SELECT 1 FROM dots WHERE owner=? AND lower(name)=lower(?) AND id<>?",
                      (g.uid,name,dot_id if action=="edit" else 0)).fetchone():
            abort(409,"That name is already in use. Check archived dots too.")
        if action == "create":
            db.execute("INSERT INTO dots(owner,name,color) VALUES(?,?,?)",(g.uid,name,color))
            return
        result = db.execute("UPDATE dots SET name=?,color=? WHERE owner=? AND id=?",
                            (name,color,g.uid,dot_id))
    elif action in ("archive","restore"):
        result = db.execute("UPDATE dots SET archived=? WHERE owner=? AND id=?",
                            (int(action=="archive"),g.uid,dot_id))
    elif action == "delete" and request.form.get("confirm")=="yes":
        result = db.execute("DELETE FROM dots WHERE owner=? AND id=?",(g.uid,dot_id))
    else:
        abort(400)
    if not result.rowcount:
        abort(404)

"""Account-owned saved items and quick actions."""
from contextlib import closing
from datetime import date
from pathlib import Path
import re
import time
from urllib.parse import urlsplit, urlencode

from flask import Blueprint, abort, g, redirect, render_template, request
from modules.storage import connect, lock

bp = Blueprint("forgetful", __name__, url_prefix="/forgetful",
               static_folder=str(Path(__file__).resolve().parents[2] / "frontend" / "forgetful"),
               static_url_path="/assets")
KINDS = dict(link="Links", phone="Phones", address="Addresses", note="Notes", person="People")
LIMIT = 24
NOTE_LIMIT = 100_000
OTHER_LIMIT = 20_000
PERSON_ICONS = {"bear": "Bear hood", "beard": "Beard", "hearts": "Heart eyes",
                "curls": "Curly hair", "glasses": "Glasses"}
PERSON_EMOJIS = {
    "\U0001f468": "Short brown hair", "\U0001f9d4": "Full beard", "\U0001f469": "Black bob",
    "\U0001f469\u200d\U0001f9b1": "Dark curls", "\U0001f474": "Silver hair and glasses",
    "afro": "Afro", "fringe": "Straight bangs", "bald": "Bald with beard",
    "bun": "High bun", "blond": "Blond waves", "taper": "Short curls",
    "red": "Red hair and freckles", "specs": "Black hair and glasses",
    "braids": "Braids", "grey": "Silver bob", "waves": "Brown waves",
    "mustache": "Mustache", "puffs": "Twin puffs", "crop": "Black crop",
    "ginger": "Ginger beard",
}


def normalize(name, content, kind):
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    if len(content) > NOTE_LIMIT:
        abort(400, f"Notes can contain up to {NOTE_LIMIT:,} characters.")
    if not name or (not content and kind != "person") or len(name) > 100 or "\0" in name + content:
        abort(400, "Enter a name and content within the size limits.")
    phone = re.sub(r"[\s().-]", "", content)
    number = re.fullmatch(r"\+?[0-9]{7,15}", phone)
    domain = re.fullmatch(r"(?:[\w-]+\.)+[a-zA-Z]{2,}(?::\d+)?(?:[/?#]\S*)?", content)
    if kind == "auto":
        if domain or content.lower().startswith(("https://", "http://")):
            kind = "link"
        else:
            kind = "phone" if number else "note"
    if kind == "prompt":
        kind = "note"
    if kind not in KINDS:
        abort(400)
    if kind not in ("note", "person") and len(content) > OTHER_LIMIT:
        abort(400, f"Links, addresses and phones can contain up to {OTHER_LIMIT:,} characters.")
    if kind == "phone" and not number:
        abort(400, "Enter a phone number with 7 to 15 digits.")
    if kind == "link":
        if domain:
            content = "https://" + content
        try:
            url = urlsplit(content)
            if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
                    or re.search(r"[\s\\\x00-\x1f]", content) or url.port == 0):
                raise ValueError
        except ValueError:
            abort(400, "Use a valid http or https website address.")
    return name, content, "note" if kind == "person" else kind


def person_fields(form):
    values = []
    for field, limit in (("emoji", 16), ("met_at", 150), ("detail", 300), ("met_on", 10)):
        value = form.get(field, "").strip()
        if len(value) > limit or "\0" in value:
            abort(400, "Check the length of the person details.")
        values.append(value)
    if values[0] and values[0] not in PERSON_EMOJIS:
        abort(400, "Choose an emoji from the list.")
    if values[3]:
        try:
            values[3] = date.fromisoformat(values[3]).isoformat()
        except ValueError:
            abort(400, "Enter a valid date.")
    if form.get("action") == "create":
        values[0] = values[0] or next(iter(PERSON_EMOJIS))
    return values


def destination(item):
    value = item["content"]
    if item["kind"] == "link":
        return value
    if item["kind"] == "phone":
        return "tel:" + re.sub(r"[\s().-]", "", value)
    if item["kind"] == "address":
        return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": value})


def write(db, action, archive):
    form = request.form
    key = (g.uid, form.get("id", type=int), int(archive))
    where = " WHERE owner=? AND id=? AND archived=?"
    if action == "delete" and form.get("confirm") == "yes" and request.endpoint in ("forgetful.saved", "forgetful.archive"):
        sql = "DELETE FROM saved_items"
    elif archive:
        if action == "restore":
            sql = "UPDATE saved_items SET archived=0"
        else:
            abort(400)
    elif action in ("create", "edit"):
        values = normalize(form.get("name", "").strip(), form.get("content", "").strip(), form.get("kind", "auto"))
        person = person_fields(form) if form.get("kind") == "person" else None
        if action == "create":
            receipt = form.get("receipt", "")
            if not re.fullmatch("[a-f0-9]{32}", receipt):
                abort(400)
            result = db.execute("""INSERT INTO saved_items(owner,receipt,name,content,kind)
                          VALUES(?,?,?,?,?) ON CONFLICT(owner,receipt) DO NOTHING RETURNING id""",
                                (g.uid, receipt, *values)).fetchone()
            if not result:
                return
        else:
            result = db.execute("UPDATE saved_items SET name=?,content=?,kind=?" + where + " RETURNING id",
                                (*values, *key)).fetchone()
            if not result:
                abort(404)
        if person is not None:
            db.execute("""INSERT INTO saved_people(item_id,emoji,met_at,detail,met_on)
                          VALUES(?,?,?,?,?) ON CONFLICT(item_id) DO UPDATE SET
                          emoji=COALESCE(NULLIF(excluded.emoji,''),saved_people.emoji),met_at=excluded.met_at,
                          detail=excluded.detail,met_on=excluded.met_on""", (result[0], *person))
        elif action == "edit":
            db.execute("DELETE FROM saved_people WHERE item_id=?", (result[0],))
        return
    elif action == "use":
        sql = "UPDATE saved_items SET used_at=?"
        key = (time.time_ns() // 1000, *key)
    elif action in ("favorite", "unfavorite", "archive"):
        sql = {"favorite": "UPDATE saved_items SET favorite=1",
               "unfavorite": "UPDATE saved_items SET favorite=0",
               "archive": "UPDATE saved_items SET archived=1"}[action]
    else:
        abort(400)
    if not db.execute(sql + where, key).rowcount:
        abort(404)


@bp.route("/", methods=["GET", "POST"])
@bp.route("/saved", endpoint="saved", methods=["GET", "POST"])
@bp.route("/archive", endpoint="archive", methods=["GET", "POST"])
def home():
    page = request.endpoint.split(".")[-1]
    archive = page == "archive"
    form = request.form
    query = form.get("q", "").strip()
    category = form.get("category", "")
    if category == "prompt":
        category = "note"
    offset = form.get("offset", 0, type=int)
    if len(query) > 200 or "\0" in query or category not in ("", "favorites", *KINDS) or not 0 <= offset <= 2147483647:
        abort(400)
    with closing(connect()) as db, db:
        action = form.get("action")
        if request.method == "POST" and action != "search":
            lock(db)
            write(db, action, archive)
            if action == "use":
                return "", 204
            return redirect(request.path, 303)
        sql = """SELECT s.*,p.item_id,p.emoji,p.met_at,p.detail,p.met_on
                 FROM saved_items s LEFT JOIN saved_people p ON p.item_id=s.id
                 WHERE s.owner=? AND s.archived=?"""
        args = [g.uid, int(archive)]
        if query:
            pattern = "%" + query.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
            searchable = ("name", "content", "met_at", "detail", "met_on", "emoji")
            sql += " AND (" + " OR ".join(f"lower({col}) LIKE lower(?) ESCAPE '!'" for col in searchable) + ")"
            args.extend([pattern] * len(searchable))
        if category == "favorites":
            sql += " AND favorite=1"
        elif category == "person":
            sql += " AND p.item_id IS NOT NULL"
        elif category == "note":
            sql += " AND p.item_id IS NULL AND kind IN ('note','prompt')"
        elif category:
            sql += " AND p.item_id IS NULL AND kind=?"
            args.append(category)
        dashboard = page == "home" and not (query or category)
        order = "favorite DESC, used_at DESC, id DESC" if dashboard else "lower(name),id"
        rows = db.execute(sql + " ORDER BY " + order + " LIMIT ? OFFSET ?", (*args, LIMIT+1, offset)).fetchall()
    for row in rows:
        if row["item_id"] is not None:
            row["kind"] = "person"
            row["emoji"] = row["emoji"] or next(iter(PERSON_EMOJIS))
        elif row["kind"] == "prompt":
            row["kind"] = "note"
    return render_template("forgetful/index.html", page=page, archive=archive, dashboard=dashboard,
                           note_limit=NOTE_LIMIT, other_limit=OTHER_LIMIT,
                           kinds=KINDS, person_icons=PERSON_ICONS, person_emojis=PERSON_EMOJIS, destination=destination, query=query, category=category,
                           items=rows[:LIMIT], more=len(rows)>LIMIT, offset=offset, limit=LIMIT)

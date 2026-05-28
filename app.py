from flask import Flask, render_template, request, redirect, session, jsonify
from db import get_db, init_db
from iterator import PostIterator

app = Flask(__name__)
app.secret_key = "secret"

init_db()

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE username=?",
            (username,)
        ).fetchone()

        if user:
            error = "Username already exists"
        else:
            conn.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            conn.commit()
            return redirect("/login")

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        ).fetchone()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect("/")
        else:
            error = "User not found"

    return render_template("login.html", error=error)


@app.route("/create", methods=["GET", "POST"])
def create_post():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        content = request.form["content"]

        conn = get_db()
        conn.execute(
            "INSERT INTO posts (user_id, content) VALUES (?, ?)",
            (session["user_id"], content)
        )
        conn.commit()

        return redirect("/")

    return render_template("create_post.html", username=session.get("username"))


@app.route("/delete/<int:post_id>")
def delete_post(post_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()

    conn.execute(
        "DELETE FROM posts WHERE id=? AND user_id=?",
        (post_id, session["user_id"])
    )
    conn.commit()

    return redirect("/")


@app.route("/like/<int:post_id>")
def like_post(post_id):
    if "user_id" not in session:
        return jsonify({"error": "not_logged"}), 401

    conn = get_db()
    user_id = session["user_id"]

    existing = conn.execute(
        "SELECT * FROM likes WHERE user_id=? AND post_id=?",
        (user_id, post_id)
    ).fetchone()

    if existing:
        conn.execute(
            "DELETE FROM likes WHERE user_id=? AND post_id=?",
            (user_id, post_id)
        )
    else:
        conn.execute(
            "INSERT INTO likes (user_id, post_id) VALUES (?, ?)",
            (user_id, post_id)
        )

    conn.commit()

    count = conn.execute(
        "SELECT COUNT(*) FROM likes WHERE post_id=?",
        (post_id,)
    ).fetchone()[0]

    return jsonify({
        "likes": count
    })


@app.route("/")
@app.route("/")
def feed():
    conn = get_db()

    iterator = PostIterator(conn, batch_size=5)

    posts = []

    while iterator.has_next():
        post = iterator.next()
        if post:
            posts.append(post)
        else:
            break

    comments = conn.execute("""
        SELECT 
            comments.id,
            comments.post_id,
            comments.user_id,
            comments.parent_id,
            comments.content,
            users.username,
            COALESCE((
                SELECT COUNT(*) 
                FROM comment_likes 
                WHERE comment_likes.comment_id = comments.id
            ), 0) AS likes
        FROM comments
        JOIN users ON users.id = comments.user_id
        ORDER BY comments.id ASC
    """).fetchall()

    return render_template(
        "feed.html",
        posts=posts,
        comments=comments,
        username=session.get("username"),
        user_id=session.get("user_id")
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/comment/<int:post_id>", methods=["POST"])
def comment(post_id):
    if "user_id" not in session:
        return jsonify({"error": "not_logged"}), 401

    content = request.form["content"]

    conn = get_db()
    cur = conn.execute(
        "INSERT INTO comments (post_id, user_id, content) VALUES (?, ?, ?)",
        (post_id, session["user_id"], content)
    )
    conn.commit()

    comment_id = cur.lastrowid
    username = session["username"]

    return jsonify({
        "id": comment_id,
        "content": content,
        "username": username,
        "likes": 0
    })


@app.route("/reply/<int:comment_id>/<int:post_id>", methods=["POST"])
def reply(comment_id, post_id):
    if "user_id" not in session:
        return redirect("/login")

    content = request.form["content"]

    conn = get_db()
    conn.execute(
        "INSERT INTO comments (post_id, user_id, parent_id, content) VALUES (?, ?, ?, ?)",
        (post_id, session["user_id"], comment_id, content)
    )
    conn.commit()

    return redirect("/")


@app.route("/like_comment/<int:comment_id>")
def like_comment(comment_id):
    if "user_id" not in session:
        return jsonify({"error": "not_logged"}), 401

    conn = get_db()
    uid = session["user_id"]

    existing = conn.execute(
        "SELECT * FROM comment_likes WHERE user_id=? AND comment_id=?",
        (uid, comment_id)
    ).fetchone()

    if existing:
        conn.execute(
            "DELETE FROM comment_likes WHERE user_id=? AND comment_id=?",
            (uid, comment_id)
        )
    else:
        conn.execute(
            "INSERT INTO comment_likes (user_id, comment_id) VALUES (?, ?)",
            (uid, comment_id)
        )

    conn.commit()

    count = conn.execute(
        "SELECT COUNT(*) FROM comment_likes WHERE comment_id=?",
        (comment_id,)
    ).fetchone()[0]

    return jsonify({
        "likes": count
    })


@app.route("/delete_comment/<int:comment_id>")
def delete_comment(comment_id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()

    conn.execute(
        "DELETE FROM comments WHERE id=? AND user_id=?",
        (comment_id, session["user_id"])
    )

    conn.commit()

    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
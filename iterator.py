class PostIterator:
    def __init__(self, db, batch_size=5):
        self.db = db
        self.batch_size = batch_size
        self.offset = 0
        self.buffer = []

    def _load_batch(self):
        self.buffer = self.db.execute("""
            SELECT 
                posts.id,
                posts.content,
                posts.user_id,
                users.username,
                COALESCE(COUNT(likes.post_id), 0) AS likes
            FROM posts
            JOIN users ON users.id = posts.user_id
            LEFT JOIN likes ON likes.post_id = posts.id
            GROUP BY posts.id
            ORDER BY posts.id DESC
            LIMIT ? OFFSET ?
        """, (self.batch_size, self.offset)).fetchall()

        self.offset += self.batch_size

    def has_next(self):
        if not self.buffer:
            self._load_batch()
        return len(self.buffer) > 0

    def next(self):
        if not self.buffer:
            self._load_batch()

        if self.buffer:
            return self.buffer.pop(0)

        return None
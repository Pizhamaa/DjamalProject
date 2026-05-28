class User:
    def __init__(self, id, username):
        self.id = id
        self.username = username


class Post:
    def __init__(self, id, user, content, likes):
        self.id = id
        self.user = user
        self.content = content
        self.likes = likes
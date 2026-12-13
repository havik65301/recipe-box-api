Cache key: "recipe_list"
Writes that invalidate it: create, update, delete recipe
Never-cache: POST /register, POST /login, GET /recipes/<id> because of sensitive data and fast changes.
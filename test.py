from app import create_app

dev_app = create_app("development")
prod_app = create_app("production")

print("dev DEBUG:", dev_app.config["DEBUG"])
print("prod DEBUG:", prod_app.config["DEBUG"])
print("dev TESTING:", dev_app.config.get("TESTING"))
print("prod TESTING:", prod_app.config.get("TESTING"))
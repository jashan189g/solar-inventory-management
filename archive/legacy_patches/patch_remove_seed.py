import re

def patch():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Find the start of the seeding logic
    seed_start = content.find("    # Seed initial items if empty")
    if seed_start == -1:
        print("Could not find seed start")
        return

    # Find the commit after the seeding logic
    commit_idx = content.find("    db.commit()", seed_start)
    if commit_idx == -1:
        print("Could not find db.commit()")
        return

    # Cut out the seeding code
    new_content = content[:seed_start] + content[commit_idx:]

    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Seeding logic removed successfully.")

if __name__ == '__main__':
    patch()

# Temporary user-specific storage.
# We will replace this with DynamoDB.

entries_by_user = {}


def get_user_entries(user_id):
    return entries_by_user.setdefault(user_id, {})


def save_entry(user_id, entry):
    user_entries = get_user_entries(user_id)
    user_entries[entry["entry_id"]] = entry


def get_entry(user_id, entry_id):
    return get_user_entries(user_id).get(entry_id)


def delete_entry(user_id, entry_id):
    user_entries = get_user_entries(user_id)
    return user_entries.pop(entry_id, None)

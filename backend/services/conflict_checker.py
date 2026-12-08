
def normalize_name(name):
    return name.lower().strip().replace("-", " ")


def check_conflicts(ingredient, skin_profile):

    allergies = [
        normalize_name(item)
        for item in skin_profile.get("allergies", [])
    ]

    avoid_list = [
        normalize_name(item)
        for item in skin_profile.get("avoid_list", [])
    ]

    ingredient_name = normalize_name(ingredient["name"])

    aliases = [
        normalize_name(alias)
        for alias in ingredient.get("aliases", [])
    ]

    avoid_tags = [
        normalize_name(tag)
        for tag in ingredient.get("avoid_tags", [])
    ]

    # Names that represent this ingredient
    possible_names = [ingredient_name] + aliases

    # Check allergies
    allergy_matches = [
        allergy
        for allergy in allergies
        if allergy in possible_names or allergy in avoid_tags
    ]

    # Check user's avoid-list
    avoid_matches = [
        item
        for item in avoid_list
        if item in possible_names or item in avoid_tags
    ]

    return {
        "allergy_conflict": len(allergy_matches) > 0,
        "avoid_list_conflict": len(avoid_matches) > 0,
        "allergy_matches": allergy_matches,
        "avoid_list_matches": avoid_matches
    }

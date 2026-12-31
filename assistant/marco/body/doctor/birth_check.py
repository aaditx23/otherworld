"""Before a life begins: is this character complete, and do they fit this world?"""

TRAITS = ("openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism")
FRIENDSHIP = ("story", "closeness", "trust", "forgiving", "teasing")
WORDS = {
    "texts": """share_big share_good share_bad share_guarded catch_up share_also follow_up follow_up_small follow_up_sad
        follow_up_told miss miss_guarded tease worry worry_silent remember remember_missed remember_date plan recall
        answer_warm answer_plan answer_gentle answer_thaw answer_flat answer_sorry_quick answer_sorry_slow
        answer_hard_time answer_good_news answer_glad answer_guarded bye""",
    "ago": "month year",
    "news": "decided finished gave_up on_hold teacher learned ill",
    "memories": "you_said ignored brushed_off sorry came_back",
    "lessons": """answers_fast answers_same_day answers_slowly there_for_me not_there sometimes_there few_words
        gets_my_jokes says_sorry managed_after_all wanting_not_enough harder_than_it_looks good_at_making confidant""",
}


def problems(world, character):
    """Everything that would trip a life up later, in plain words. An empty list means all is well."""
    found = [f"who.toml has no {name}" for name in ("name", "about", "coins", "traits", "likes") if name not in character]
    found += [f"who.toml has no trait called {name}" for name in TRAITS if name not in character.get("traits", {})]
    if "goals" in world:
        found += [f"who.toml does not say how much {name} matters, under [wants]" for name in world["wants"] if name not in character.get("wants", {})]
    if "friend" in character:
        found += [f"who.toml has no {name} under [friend]" for name in FRIENDSHIP if name not in character["friend"]]
    found += [f"who.toml knows {name}, who does not live in this world" for name in character.get("knows", {}) if name not in world["people"]]
    place = character.get("job", {}).get("place")
    if place and place not in world["places"]:
        found.append(f"the job is at the {place}, which is not in this world")
    found += [f"voice.toml has nothing for {name} under [{part}]" for part, names in WORDS.items() for name in names.split()
              if not world["voice"].get(part, {}).get(name)]
    return found

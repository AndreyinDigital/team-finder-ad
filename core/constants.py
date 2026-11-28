SKILL_NAME_MAX_LENGTH = 100
USER_NAME_MAX_LENGTH = 150
PHONE_MAX_LENGTH = 40
PHONE_SUBSCRIBER_LENGTH = 10
PROJECT_NAME_MAX_LENGTH = 200
PROJECT_STATUS_MAX_LENGTH = 10

FIRST_PAGE = 1
ITEMS_PER_PAGE = 12
SKILL_SEARCH_LIMIT = 10

USER_FILTERS = {
    "owners-of-favorite-projects": (
        "owned_projects__favorites",
        "Авторы избранных проектов",
    ),
    "owners-of-participating-projects": (
        "owned_projects__participants",
        "Авторы проектов, в которых я участвую",
    ),
    "interested-in-my-projects": (
        "favorites__owner",
        "Пользователи, которым нравятся мои проекты",
    ),
    "participants-of-my-projects": (
        "participating_projects__owner",
        "Участники моих проектов",
    ),
}

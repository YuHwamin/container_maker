# Idle detection
IDLE_CPU_THRESHOLD_PERCENT = 5.0  # below this = "idle" for a given sample
IDLE_THRESHOLD_SECONDS = 120  # continuous idle time before reclaim
CPU_POLL_INTERVAL_SECONDS = 15  # background loop tick interval

# Redis infra container
REDIS_INFRA_CONTAINER_NAME = "container-maker-redis"
REDIS_VOLUME_NAME = "container-maker-redis-data"
REDIS_PORT = 6379

# Labels
LABEL_KEY = "created-by"
LABEL_VALUE = "container-maker"
ROLE_LABEL_KEY = "container-maker-role"
ROLE_USER = "user"
ROLE_INFRA = "infra"
APP_ID_LABEL_KEY = "container-maker-app-id"

# Committed ("pending") images
COMMITTED_IMAGE_REPOSITORY = "container-maker-pending"

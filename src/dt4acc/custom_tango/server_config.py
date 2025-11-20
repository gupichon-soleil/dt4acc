SERVER_NAME = "R1"
INSTANCE_NAME = "MAG"


# Keep instance name configurable but align class with user requirement
SERVER_CLASS = "Mag"
SERVER_INSTANCE = f"{SERVER_CLASS}/{INSTANCE_NAME}"


DEVICE_NAME_FORMAT = "{device_type}_{name}"
FULL_DEVICE_NAME_FORMAT = f"{SERVER_NAME}/{{device_name}}"
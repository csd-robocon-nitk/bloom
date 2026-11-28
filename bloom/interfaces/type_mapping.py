ROS_TO_IDL = {
    "bool": "boolean",
    "byte": "octet",
    "char": "char",
    "float32": "float",
    "float64": "double",
    "int8": "int8",
    "uint8": "uint8",
    "int16": "int16",
    "uint16": "uint16",
    "int32": "int32",
    "uint32": "uint32",
    "int64": "int64",
    "uint64": "uint64",
    "string": "string",
}


def ros_type_to_idl(ros_type: str) -> str:
    if ros_type not in ROS_TO_IDL:
        raise ValueError(f"Unsupported ROS type: {ros_type}")

    return ROS_TO_IDL[ros_type]
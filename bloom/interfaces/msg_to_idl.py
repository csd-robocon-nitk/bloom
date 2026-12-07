from bloom.interfaces.type_mapping import ros_type_to_idl
from bloom.interfaces.ros_msg import ROSMessage


def generate_idl(message: ROSMessage, package_name: str) -> str:
    lines = [
        f"module {package_name}",
        "{",
        "    module msg",
        "    {",
        f"        struct {message.name}",
        "        {"
    ]

    for field in message.fields:
        idl_type = ros_type_to_idl(field.type)

        if field.array_size is not None:
            if field.array_size == "":
                raise ValueError(
                    f"Unbounded arrays are not supported yet: {field.name}"
                )

            idl_type = f"{idl_type}[{field.array_size}]"

        lines.append(f"            {idl_type} {field.name};")

    lines.extend([
        "        };",
        "    };",
        "};"
    ])

    return "\n".join(lines)

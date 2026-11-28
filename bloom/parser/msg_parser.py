import re
from pathlib import Path

from bloom.interfaces.ros_msg import ROSMessage, ROSField, ROSConstant


FIELD_PATTERN = re.compile(
    r"^([\w/]+(?:<=\d+)?)(\[[^\]]*\])?\s+(\w+)$"
)

CONSTANT_PATTERN = re.compile(
    r"^([\w/]+)\s+(\w+)=(.*)$"
)


def parse_msg_file(file_path: str) -> ROSMessage:
    path = Path(file_path)

    message = ROSMessage(name=path.stem)

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            line = line.split("#", 1)[0].strip()

            if not line:
                continue

            constant_match = CONSTANT_PATTERN.match(line)

            if constant_match:
                msg_type, name, value = constant_match.groups()

                message.constants.append(
                    ROSConstant(
                        type=msg_type,
                        name=name,
                        value=value.strip()
                    )
                )
                continue

            field_match = FIELD_PATTERN.match(line)

            if field_match:
                msg_type, array, name = field_match.groups()

                array_size = array[1:-1] if array else None

                message.fields.append(
                    ROSField(
                        type=msg_type,
                        name=name,
                        array_size=array_size
                    )
                )
                continue

            raise ValueError(
                f"Invalid message syntax at {path}:{line_number}: {line}"
            )

    return message
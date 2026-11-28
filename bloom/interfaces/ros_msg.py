from dataclasses import dataclass, field


@dataclass
class ROSField:
    type: str
    name: str
    array_size: str | None = None


@dataclass
class ROSConstant:
    type: str
    name: str
    value: str


@dataclass
class ROSMessage:
    name: str
    fields: list[ROSField] = field(default_factory=list)
    constants: list[ROSConstant] = field(default_factory=list)
"""
Real-world typing edge cases to test diagnostic accuracy across ty, Pyrefly, Zuban, Pyright, and mypy.
Includes valid advanced typing constructs (Protocols, Generics, TypeGuards, ParamSpec)
plus intentional bugs marked with `# EXPECT_ERROR` to compare false negatives/positives.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, ParamSpec, Protocol, TypedDict, TypeGuard, TypeVar

T = TypeVar("T")
P = ParamSpec("P")
R = TypeVar("R")


class Store(Protocol[T]):
    def get(self, key: str) -> T | None: ...
    def put(self, key: str, value: T) -> None: ...


@dataclass(frozen=True)
class User:
    id: int
    email: str


class InMemoryUserStore:
    def __init__(self) -> None:
        self._data: dict[str, User] = {}

    def get(self, key: str) -> User | None:
        return self._data.get(key)

    def put(self, key: str, value: User) -> None:
        self._data[key] = value


def use_store(store: Store[User]) -> User | None:
    return store.get("u-1")


class TokenPayload(TypedDict):
    sub: str
    exp: int


def is_str_list(val: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(x, str) for x in val)


def traced(fn: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return fn(*args, **kwargs)

    return wrapper


@traced
def greet(name: str, excited: bool = False) -> str:
    return f"Hello, {name}{'!' if excited else ''}"


def check_valid() -> None:
    s = InMemoryUserStore()
    _u = use_store(s)
    items: list[object] = ["a", "b"]
    if is_str_list(items):
        _joined = ",".join(items)
    _msg = greet("Alice", excited=True)


def check_intentional_errors() -> None:
    # EXPECT_ERROR: wrong type for TypedDict field `exp`
    _bad_payload: TokenPayload = {"sub": "123", "exp": "not-an-int"}  # type: ignore[typeddict-item]
    # EXPECT_ERROR: wrong argument type for ParamSpec-decorated function
    _bad_call = greet(42)  # type: ignore[arg-type]

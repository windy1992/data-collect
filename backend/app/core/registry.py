from typing import Generic, TypeVar

T = TypeVar("T")


class Registry(Generic[T]):
    """简单的插件注册表: 按 type 名注册实现类, 动态实例化。"""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._registry: dict[str, type[T]] = {}

    def register(self, name: str):
        def decorator(cls: type[T]) -> type[T]:
            self._registry[name] = cls
            return cls

        return decorator

    def create(self, name: str, *args, **kwargs) -> T:
        if name not in self._registry:
            raise ValueError(f"未知的 {self.kind} 类型: {name}")
        return self._registry[name](*args, **kwargs)

    def types(self) -> list[str]:
        return sorted(self._registry.keys())


crawler_registry: Registry = Registry("crawler")
parser_registry: Registry = Registry("parser")
sinker_registry: Registry = Registry("sinker")

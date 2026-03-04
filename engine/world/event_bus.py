from __future__ import annotations

from collections import defaultdict
from typing import DefaultDict, Dict, Iterator, List, Type, TypeVar, cast

T = TypeVar("T")


class EventBus:
    """
    Event bus per simulator ECS:
    - eventi indicizzati per tipo (O(1) emit, O(k) read per tipo)
    - broadcast: gli eventi NON vengono consumati quando letti
    - clear() a fine tick
    - iter_events() usa snapshot per evitare che eventi emessi durante l'iterazione
      entrino nello stesso loop in modo imprevedibile
    """

    def __init__(self) -> None:
        self._events_by_type: DefaultDict[type, List[object]] = defaultdict(list)

    def emit(self, event: object) -> None:
        """Aggiunge un'istanza evento al bus."""
        self._events_by_type[type(event)].append(event)

    def iter_events(self, event_type: Type[T]) -> Iterator[T]:
        events = self._events_by_type.get(event_type)

        if not events:
            return iter(())

        snapshot = tuple(events)
        return iter(cast(tuple[T, ...], snapshot))

    def clear(self) -> None:
        """Svuota tutti gli eventi (da chiamare a fine tick)."""
        self._events_by_type.clear()

    def count(self, event_type: type | None = None) -> int:
        """Utile per debug: conta eventi totali o di un tipo."""
        if event_type is None:
            return sum(len(lst) for lst in self._events_by_type.values())
        return len(self._events_by_type.get(event_type, ()))

    def debug_dump(self) -> Dict[str, int]:
        """Utile per debug: quanti eventi per tipo."""
        return {t.__name__: len(lst) for t, lst in self._events_by_type.items()}
    


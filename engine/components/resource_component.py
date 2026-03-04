# engine/components/resource_component.py

from engine.ecs.component import Component


class ResourceComponent(Component):
    """
    Dati delle risorse di un'entità.
    { resource_id: {"value": int, "max": int | None} }
    """

    def __init__(self, resources: dict[str, dict] | None = None) -> None:
        # { resource_id: {"value": int, "max": int | None} }
        self.resources: dict[str, dict] = {}
        if resources:
            for rid, cfg in resources.items():
                self.resources[rid] = {
                    "value": int(cfg.get("value", cfg.get("start", 0))),
                    "max":   cfg.get("max", None),
                }

def summarize_views(items):
    values = []
    for item in items:
        value = item.get("views") if isinstance(item, dict) else None
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("views must be an integer")
        values.append(value)
    return {"count": len(values), "total": sum(values), "min": min(values) if values else None, "max": max(values) if values else None}

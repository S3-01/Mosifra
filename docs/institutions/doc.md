# `institutions` application

[← Back to the main documentation](../doc.md)

The `institutions` application stores institutions and provides an authenticated page to consult their list.

## Model

`Institution` has three required fields: `name`, `domain` and `address`. Institutions are ordered alphabetically by name.

## Institution list

The page at `/institutions/` displays the name, domain and address of each institution. If the list is empty, it displays “Aucune institution à afficher.” Login is required to view the page.

## Tests

```
docker compose --env-file .env -f docker/compose.yaml exec web python manage.py test apps.institutions
```

[← Back to the main documentation](../doc.md)

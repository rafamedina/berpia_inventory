# Comandos del entorno local

Se ejecutan desde la carpeta `Ejemplo/`. Para cambiar puertos, versiones o nombres: `cp .env.example .env`.

## Desarrollo

```bash
docker compose up -d          # http://localhost:8069 (admin/admin)
docker compose logs -f odoo
docker compose down           # con -v borra también los datos
```

## Tests

```bash
docker compose -f docker-compose.test.yml up --abort-on-container-exit
docker compose -f docker-compose.test.yml down -v
```

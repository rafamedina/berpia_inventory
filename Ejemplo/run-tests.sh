#!/bin/bash
# ──────────────────────────────────────────────
#  🧪 Ejecutar Tests en Docker Local (Efímero)
# ──────────────────────────────────────────────
# Uso:
#   ./scripts/run-tests.sh          → Todos los tests
#   ./scripts/run-tests.sh unit     → Todos menos los de interfaz
#   ./scripts/run-tests.sh int      → Solo los de interfaz (etiqueta ui)
#
# Los tests se auto-descubren desde tests/__init__.py.
# No necesitas listar clases manualmente.
# Al terminar, los contenedores se eliminan automáticamente.
# ──────────────────────────────────────────────

set -e

COMPOSE_FILE="docker-compose.test.yml"
MODE="${1:-all}"

# Asegurar limpieza incluso si el script falla
cleanup() {
    echo ""
    echo "🧹 Limpiando contenedores y volúmenes..."
    docker compose -f "$COMPOSE_FILE" down -v --remove-orphans 2>/dev/null || true
}
trap cleanup EXIT

echo "══════════════════════════════════════════"
echo "  🧪 Tests Docker Local — Inventario"
echo "══════════════════════════════════════════"
echo ""

# Limpiar estado previo (por si quedaron contenedores huérfanos)
docker compose -f "$COMPOSE_FILE" down -v --remove-orphans 2>/dev/null || true

EXIT_CODE=0

case "$MODE" in
  unit)
    echo "🔬 Ejecutando Unit Tests..."
    ODOO_TEST_TAGS="/Inventario,-ui" docker compose -f "$COMPOSE_FILE" run --rm odoo-test || EXIT_CODE=$?
    ;;
  int|integration)
    echo "🌐 Ejecutando tests de interfaz (etiqueta ui)..."
    ODOO_TEST_TAGS="ui/Inventario" docker compose -f "$COMPOSE_FILE" run --rm odoo-test || EXIT_CODE=$?
    ;;
  all)
    echo "🧪 Ejecutando todos los tests..."
    docker compose -f "$COMPOSE_FILE" run --rm odoo-test || EXIT_CODE=$?
    ;;
  *)
    echo "❌ Modo no reconocido: $MODE"
    echo "   Uso: $0 [unit|int|all]"
    exit 1
    ;;
esac

echo ""
echo "══════════════════════════════════════════"
if [ "$EXIT_CODE" -eq 0 ]; then
  echo "  ✅ Tests completados exitosamente"
else
  echo "  ❌ Tests completados con errores (exit code: $EXIT_CODE)"
fi
echo "══════════════════════════════════════════"

exit $EXIT_CODE

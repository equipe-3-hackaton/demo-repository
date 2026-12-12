"""Read the configured CLI quota without sending a story or using generation credits."""

from app.providers.antigravity import quota

if __name__ == "__main__":
    print(quota() or "Quota indisponible. Vérifier agy login.")

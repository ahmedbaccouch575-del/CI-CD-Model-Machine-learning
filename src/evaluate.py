"""Quality gate : échoue (exit 1) si la métrique est sous le seuil"""
import json
import os
import sys

THRESHOLD = float(os.getenv("MIN_ACCURACY", "0.90"))

with open("model/metrics.json") as f:
    acc = json.load(f)["accuracy"]

print(f"accuracy={acc:.4f} | seuil={THRESHOLD}")
if acc < THRESHOLD:
    print("Modèle refusé : performance insuffisante")
    sys.exit(1)
print("Modèle validé")

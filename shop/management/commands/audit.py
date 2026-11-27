import json

from django.core.management.base import BaseCommand, CommandError

from shop import auditoria, impl


class Command(BaseCommand):
    help = "Audita la seguridad de la tienda sin navegador (usa --source team|ai|solution con manage.py)."

    def add_arguments(self, parser):
        parser.add_argument("--only", choices=["static", "dynamic"], help="solo la revisión de archivos o solo las sondas")
        parser.add_argument("--json", action="store_true", help="salida en JSON (para otra herramienta o un agente)")
        parser.add_argument("--strict", action="store_true", help="terminar con error si hay hallazgos")

    def handle(self, *args, **options):
        findings = auditoria.run_all(options["only"])
        if options["json"]:
            self.stdout.write(json.dumps(
                {"source": impl.SOURCE, "findings": [f.as_dict() for f in findings]}, ensure_ascii=False, indent=2))
        else:
            self.stdout.write(f"\nAuditoría de la tienda — código de: {impl.SOURCE}\n")
            for f in sorted(findings, key=lambda f: (f.severity != "ALTO", f.code, f.where)):
                self.stdout.write(f"[{f.severity:<5}] {f.code:<10} {f.where:<34} {f.message}")
            altos = sum(1 for f in findings if f.severity == "ALTO")
            self.stdout.write(f"\n{len(findings)} hallazgo(s), {altos} de severidad ALTA.\n")
        if options["strict"] and findings:
            raise CommandError("Hay hallazgos de seguridad.")

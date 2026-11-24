"""Gera e verifica a massa JPEG local; cadastra somente em banco isolado vazio.

Exemplos na raiz, usando o Python do ambiente virtual:
  python -B scripts/prepare_experiment.py generate --count 20
  python -B scripts/prepare_experiment.py verify --count 20 --reproduce
  python -B scripts/prepare_experiment.py seed --database tgi_demo_experiment_v1
"""
import argparse
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import random
import sys

import PIL
from PIL import Image, ImageDraw
from bson import ObjectId
from pymongo import MongoClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "frontend" / "experiment-v1"
DATASET = "tgi-jpeg-experiment-v1"
DATABASE = "tgi_demo_experiment_v1"
SEED = 20261110
WIDTH, HEIGHT = 1200, 1800
QUALITY = 88
COMIC_ID = ObjectId("810000000000000000000001")
CHAPTER_IDS = {count: ObjectId(f"{0x820000000000000000000000 + count:024x}") for count in (20, 50, 100)}


def image_bytes(number):
    """Cada página tem seu próprio RNG, independente do tamanho do conjunto."""
    rng = random.Random(SEED + number)
    top = [rng.randrange(30, 210) for _ in range(3)]
    bottom = [rng.randrange(30, 210) for _ in range(3)]
    gradient = Image.new("RGB", (1, HEIGHT))
    gradient.putdata([tuple(round(a + (b - a) * y / (HEIGHT - 1)) for a, b in zip(top, bottom)) for y in range(HEIGHT)])
    background = gradient.resize((WIDTH, HEIGHT))
    # Textura determinística de baixa amplitude, somada a formas e painéis.
    texture = Image.frombytes("L", (WIDTH, HEIGHT), rng.randbytes(WIDTH * HEIGHT)).convert("RGB")
    image = Image.blend(background, texture, 0.32)
    draw = ImageDraw.Draw(image)
    for panel in range(3):
        y = 60 + panel * 560
        draw.rectangle((40, y, WIDTH - 40, y + 520), outline=(235, 235, 230), width=8)
        for _ in range(18):
            x1, y1 = rng.randrange(60, 900), rng.randrange(y + 15, y + 350)
            box = (x1, y1, x1 + rng.randrange(60, 240), y1 + rng.randrange(60, 150))
            color = tuple(rng.randrange(20, 235) for _ in range(3))
            if rng.randrange(2):
                draw.ellipse(box, fill=color, outline=(20, 25, 30), width=3)
            else:
                draw.rectangle(box, fill=color, outline=(20, 25, 30), width=3)
        for _ in range(12):
            points = [(rng.randrange(50, WIDTH - 50), rng.randrange(y + 10, y + 510)) for _ in range(3)]
            draw.line(points, fill=(245, 238, 215), width=3)
    draw.text((50, HEIGHT - 40), f"TGI SYNTHETIC V1 - PAGE {number:03d}", fill=(255, 255, 255))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=QUALITY, subsampling=0, optimize=False, progressive=False)
    return buffer.getvalue()


def file_record(number, data):
    name = f"page-{number:03d}.jpg"
    return {"name": name, "order": number, "url": f"/static/experiment-v1/{name}",
            "width": WIDTH, "height": HEIGHT, "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def manifest_config():
    return {"dataset": DATASET, "seed": SEED, "format": "JPEG", "quality": QUALITY,
            "subsampling": 0, "pillow_version": PIL.__version__,
            "jpeg_version": Image.core.jpeglib_version}


def verify(count, reproduce=False, output=OUTPUT):
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    if any(manifest.get(key) != value for key, value in manifest_config().items()):
        raise ValueError("Configuração ou versão do codificador difere do manifesto.")
    records = manifest["files"]
    if manifest["count"] != len(records) or len(records) < count:
        raise ValueError("Manifesto não contém a quantidade solicitada.")
    for number, record in enumerate(records, 1):
        if record["name"] != f"page-{number:03d}.jpg":
            raise ValueError("Nome ou ordem de arquivo inválido no manifesto.")
        data = (output / record["name"]).read_bytes()
        if record != file_record(number, data):
            raise ValueError(f"Integridade inválida na página {number}.")
        with Image.open(BytesIO(data)) as image:
            if image.format != "JPEG" or image.size != (WIDTH, HEIGHT):
                raise ValueError(f"Formato ou dimensões inválidos na página {number}.")
            image.load()
        if reproduce and image_bytes(number) != data:
            raise ValueError(f"Reprodução divergiu na página {number}.")
    return manifest


def generate(count, output=OUTPUT):
    """Acrescenta arquivos sem substituir recursos existentes."""
    output.mkdir(parents=True, exist_ok=True)
    manifest_path = output / "manifest.json"
    previous = None
    if manifest_path.exists():
        previous = verify(0, output=output)
    elif any(output.iterdir()):
        raise ValueError("Diretório contém arquivos sem manifesto. Revisão manual necessária.")
    records = list(previous["files"]) if previous else []
    for number in range(len(records) + 1, count + 1):
        data = image_bytes(number)
        record = file_record(number, data)
        target = output / record["name"]
        # Permite retomar uma geração interrompida somente se os bytes coincidirem.
        if target.exists():
            if target.read_bytes() != data:
                raise ValueError(f"Arquivo existente divergente: {target.name}")
        else:
            with target.open("xb") as stream:
                stream.write(data)
        records.append(record)
    if previous and len(records) == previous["count"]:
        return previous
    manifest = {**manifest_config(), "count": len(records), "files": records}
    # Escrever outro manifesto exige uma expansão que preserva os registros anteriores.
    temporary = output / "manifest.next.json"
    with temporary.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(manifest_path)
    return manifest


def documents(manifest):
    sys.path.insert(0, str(ROOT))
    from backend.models import ChapterSchema, ComicSchema, PageCreateSchema

    comic = ComicSchema(title="Carga experimental JPEG v1", author="Equipe TGI",
                        description="Conjunto sintético determinístico de 20, 50 e 100 páginas.",
                        tags=["sintético", "experimental"]).model_dump()
    result = [("catalogs", {"_id": COMIC_ID, **comic})]
    for count, chapter_id in CHAPTER_IDS.items():
        chapter = ChapterSchema(comic_id=str(COMIC_ID), chapter_number=count,
                                title=f"Carga de {count} páginas",
                                created_at=datetime(2026, 11, 10, tzinfo=timezone.utc)).model_dump()
        result.append(("chapters", {"_id": chapter_id, **chapter}))
        for record in manifest["files"][:count]:
            number = record["order"]
            page = PageCreateSchema(page_number=number, image_url=record["url"],
                                    width=record["width"], height=record["height"]).model_dump()
            identifier = ObjectId(f"{0x830000000000000000000000 + count * 1000 + number:024x}")
            result.append(("pages", {"_id": identifier, "chapter_id": str(chapter_id), **page}))
    return result


def seed(database_name):
    if database_name != DATABASE:
        raise ValueError(f"O único banco permitido é {DATABASE}.")
    manifest = verify(100)
    expected = documents(manifest)
    marker = {"_id": DATASET, "manifest_sha256": hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode()).hexdigest()}
    load_dotenv(ROOT / ".env", override=False)
    with MongoClient(os.getenv("MONGO_URL", "mongodb://localhost:27017"), serverSelectionTimeoutMS=3000, tz_aware=True) as client:
        database = client[database_name]
        existing = database.list_collection_names()
        if existing:
            # Reexecução completa é somente leitura. Dados diferentes exigem revisão.
            if database.experiment_metadata.find_one({"_id": DATASET}) != marker:
                raise ValueError("Banco existente sem o manifesto esperado. Nenhuma gravação autorizada.")
            for collection, document in expected:
                if database[collection].find_one({"_id": document["_id"]}) != document:
                    raise ValueError("Banco incompleto ou divergente. Solicite autorização antes de corrigir.")
            expected_counts = {"catalogs": 1, "chapters": 3, "pages": 170, "experiment_metadata": 1}
            if set(existing) != set(expected_counts) or any(
                    database[name].count_documents({}) != count for name, count in expected_counts.items()):
                raise ValueError("Banco contém documentos ou coleções inesperados.")
            return "already_verified"
        # O marcador exclusivo protege a inicialização simultânea. Nunca atualiza dados.
        database.experiment_metadata.insert_one(marker)
        database.chapters.create_index([("comic_id", 1), ("chapter_number", 1)], unique=True,
                                       name="comic_chapter_number_unique")
        database.pages.create_index([("chapter_id", 1), ("page_number", 1)], unique=True,
                                    name="chapter_page_number_unique")
        for collection, document in expected:
            database[collection].insert_one(document)
    return "created"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("generate", "verify"):
        command = actions.add_parser(action)
        command.add_argument("--count", type=int, choices=(20, 50, 100), required=True)
        if action == "verify":
            command.add_argument("--reproduce", action="store_true")
    command = actions.add_parser("seed")
    command.add_argument("--database", required=True)
    args = parser.parse_args()
    try:
        if args.action == "seed":
            print(json.dumps({"database": args.database, "status": seed(args.database),
                              "chapters": {count: str(identifier) for count, identifier in CHAPTER_IDS.items()}}))
        else:
            manifest = generate(args.count) if args.action == "generate" else verify(args.count, args.reproduce)
            print(json.dumps({"action": args.action, "count": manifest["count"],
                              "total_bytes": sum(record["size_bytes"] for record in manifest["files"])}))
    except (ValueError, OSError) as error:
        parser.exit(1, f"Preparação interrompida: {error}\n")


if __name__ == "__main__":
    main()

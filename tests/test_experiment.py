"""Segurança e reprodução da massa, sem acesso ao MongoDB."""
import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("PIL"), "Instale requirements-experiment.txt para testar o gerador")
class ExperimentTests(unittest.TestCase):
    def setUp(self):
        from scripts import prepare_experiment
        self.module = prepare_experiment

    def test_reproduction_expansion_and_noop(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            first = self.module.generate(1, output)
            before = (output / first["files"][0]["name"]).read_bytes()
            second = self.module.generate(2, output)
            self.assertEqual(first["files"], second["files"][:1])
            self.assertEqual(before, (output / first["files"][0]["name"]).read_bytes())
            self.assertEqual(second, self.module.verify(2, reproduce=True, output=output))
            with patch.object(Path, "open", side_effect=AssertionError("Tentativa de escrita")):
                # Verificar leitura usa read_text/read_bytes, que também abrem arquivos.
                with patch.object(self.module, "verify", return_value=second):
                    self.assertEqual(second, self.module.generate(1, output))

    def test_corruption_is_rejected_without_overwrite(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            manifest = self.module.generate(1, output)
            target = output / manifest["files"][0]["name"]
            target.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "Integridade"):
                self.module.generate(2, output)
            self.assertEqual(target.read_bytes(), b"corrupt")

    def test_unknown_directory_is_rejected(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "unknown.txt").write_text("keep")
            with self.assertRaisesRegex(ValueError, "sem manifesto"):
                self.module.generate(1, output)

    def test_wrong_database_is_rejected_before_connection(self):
        with patch.object(self.module, "MongoClient") as client:
            with self.assertRaisesRegex(ValueError, "único banco"):
                self.module.seed("tgi_demo_local")
            client.assert_not_called()

    def test_existing_unmarked_database_is_read_only(self):
        with patch.object(self.module, "verify", return_value={"files": []}), \
                patch.object(self.module, "documents", return_value=[]), \
                patch.object(self.module, "load_dotenv") as load_env, \
                patch.dict(os.environ, {"MONGO_URL": "mongodb://mongo.invalid:27018"}), \
                patch.object(self.module, "MongoClient") as client:
            database = client.return_value.__enter__.return_value.__getitem__.return_value
            database.list_collection_names.return_value = ["catalogs"]
            database.experiment_metadata.find_one.return_value = None
            with self.assertRaisesRegex(ValueError, "sem o manifesto"):
                self.module.seed(self.module.DATABASE)
            load_env.assert_called_once_with(self.module.ROOT / ".env", override=False)
            client.assert_called_once_with("mongodb://mongo.invalid:27018", serverSelectionTimeoutMS=3000, tz_aware=True)
            database.experiment_metadata.insert_one.assert_not_called()
            database.__getitem__.assert_not_called()

    def test_documents_share_prefix_and_satisfy_models(self):
        records = [self.module.file_record(n, b"fixture") for n in range(1, 101)]
        documents = self.module.documents({"files": records})
        self.assertEqual(len(documents), 174)
        self.assertEqual(len({str(document["_id"]) for _, document in documents}), 174)
        for count, chapter_id in self.module.CHAPTER_IDS.items():
            pages = [document for collection, document in documents
                     if collection == "pages" and document["chapter_id"] == str(chapter_id)]
            self.assertEqual([page["page_number"] for page in pages], list(range(1, count + 1)))
            self.assertEqual([page["image_url"] for page in pages], [record["url"] for record in records[:count]])

    def test_manifest_records_encoder(self):
        config = self.module.manifest_config()
        with TemporaryDirectory() as directory:
            output = Path(directory)
            self.module.generate(1, output)
            manifest_path = output / "manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["pillow_version"] = "different"
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "codificador"):
                self.module.verify(1, output=output)
        self.assertIn("jpeg_version", config)

import unittest
from pathlib import Path
from rag_preprocessing import TextCleaner, TextChunker, MetadataStructurer, ProcessedDocument, DocumentMetadata

class TestTextCleaner(unittest.TestCase):
    def setUp(self):
        self.cleaner = TextCleaner()

    def test_clean_html(self):
        HTML_TEXT = "<body><h1>Titre</h1><p>Ceci est un test.</p></body>"
        clean_text = self.cleaner.clean(HTML_TEXT)
        self.assertEqual(clean_text, "Titre Ceci est un test.")

    def test_clean_whitespace(self):
        MESSY_TEXT = "Il \n a   trop    d'espaces."
        clean_text = self.cleaner.clean(MESSY_TEXT)
        self.assertEqual(clean_text, "Il a trop d'espaces.")

class TestMetadataStructurer(unittest.TestCase):
    def setUp(self):
        self.structurer = MetadataStructurer()

    def test_extract_year_regex(self):
        text_with_year = "La coupe du monde 2022 a été fantastique. En 1998 aussi."
        year = self.structurer.extract_year(text_with_year)
        self.assertEqual(year, 2022) # Capturera la première par défaut (heuristique)
        
        text_no_year = "Aucune année ici."
        self.assertIsNone(self.structurer.extract_year(text_no_year))

    def test_extract_parent_dir_category(self):
        # Simulation d'un chemin structuré data/raw/clubs/psg.txt
        test_path = Path("data/raw/clubs/psg.txt")
        metadata = self.structurer.extract_metadata(test_path, "Le PSG est un club.")
        self.assertEqual(metadata.catégorie, "clubs")
        
    def test_fallback_category(self):
        # Simulation d'un chemin peu profond data_football/mbappe_news.txt (fallback sur le nom)
        test_path = Path("data_football/mbappe_news.txt")
        metadata = self.structurer.extract_metadata(test_path, "")
        self.assertEqual(metadata.catégorie, "joueurs")

class TestTextChunker(unittest.TestCase):
    def setUp(self):
        self.chunker = TextChunker(chunk_size=50, overlap=10)
        self.dummy_metadata = DocumentMetadata(
            source="test.txt", domaine="football", chemin_relatif="",
            catégorie="test", compétition="test", année=None
        )

    def test_word_integrity(self):
        text = "Ceci est une longue phrase utilisée pour tester."
        # chunk size 50 : "Ceci est une longue phrase utilisée pour tester." len = 48.
        # Raccourcissons le chunk_size pour forcer une coupure.
        small_chunker = TextChunker(chunk_size=15, overlap=2)
        doc = ProcessedDocument(text=text, metadata=self.dummy_metadata)
        
        chunks = small_chunker.chunk(doc)
        # 0..15 : "Ceci est une lo" -> ne doit pas couper le mot, doit s'arrêter à "Ceci est une"
        self.assertEqual(chunks[0].text, "Ceci est une")
        
    def test_infinite_loop_prevention(self):
        # Un overlap trop proche du chunk size pourrait causer une boucle (déjà géré par assert)
        # Mais testons si le fallback de prévention agit.
        # Dans ce test, "mot très long" est plus long que chunk_size
        long_word_chunker = TextChunker(chunk_size=10, overlap=5)
        text = "Mot anormalementlongquisuperededixcaracteres abc"
        doc = ProcessedDocument(text=text, metadata=self.dummy_metadata)
        chunks = long_word_chunker.chunk(doc)
        
        # Le mot fera > 10 caractères et ne contient pas d'espace: le fallback forcera la coupure brutale à chunk size
        self.assertEqual(chunks[0].text, "Mot", "Ne doit découper qu'au précédent espace")
        self.assertEqual(chunks[1].text, "anormalem") 

if __name__ == '__main__':
    unittest.main()

from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    Document,
    Recipe,
    Section,
    Sentence,
    Word,
    WordOccurrence,
)
from app.services.file_manager import FileManager
from app.services.text_parser import TextParser


class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.file_manager = FileManager()
        self.parser = TextParser()

    def get(
        self,
        document_id: int | None = None,
        name: str | None = None,
        author: str | None = None,
        publication_year: int | None = None,
        source: str | None = None,
        words: list[str] | None = None,
    ) -> list[Document]:
        query = select(Document)

        if document_id is not None:
            query = query.where(Document.document_id == document_id)

        if name:
            query = query.where(Document.name.ilike(f"%{name}%"))

        if author:
            query = query.where(Document.author.ilike(f"%{author}%"))

        if publication_year is not None:
            query = query.where(Document.publication_year == publication_year)

        if source:
            query = query.where(Document.source.ilike(f"%{source}%"))

        if words is not None:
            words = {word.strip().lower() for word in words if word.strip()}

            query = (
                query
                .join(Section, Section.document_id == Document.document_id)
                .join(Recipe, Recipe.section_id == Section.section_id)
                .join(Sentence, Sentence.recipe_id == Recipe.recipe_id)
                .join(WordOccurrence, WordOccurrence.sentence_id == Sentence.sentence_id)
                .join(Word, Word.word_id == WordOccurrence.word_id)
                .where(Word.text.in_(words))
                .distinct()
            )

        return self.db.execute(
            query.order_by(Document.document_id)
        ).scalars().all()

    async def upload_document(self, file: UploadFile) -> Document:
        existing = self.db.scalar(
            select(Document).where(
                Document.file_name == file.filename
            )
        )

        if existing:
            return existing
            
        destination = await self.file_manager.save(file)

        try:
            return self.import_document(destination)
        except Exception:
            self.db.rollback()
            self.file_manager.delete(destination)
            raise

    def import_document(self, file_path: Path) -> Document:
        text = self.file_manager.read(file_path)

        parsed_document = self.parser.parse_document(
            text=text,
            file_name=file_path.name,
        )

        document = Document(
            name=parsed_document.name,
            author=parsed_document.author,
            publication_year=parsed_document.publication_year,
            source=parsed_document.source,
            file_name=parsed_document.file_name,
        )

        self.db.add(document)
        self.db.flush()

        # cache all words in the database to avoid duplicate words
        words = self.db.execute(
            select(Word)
        ).scalars().all()

        word_cache = {
            word.text: word
            for word in words
        }

        for parsed_section in parsed_document.sections:
            section = Section(
                document_id=document.document_id,
                name=parsed_section.name,
                section_number=parsed_section.number,
            )

            self.db.add(section)
            self.db.flush()

            for parsed_recipe in parsed_section.recipes:
                recipe = Recipe(
                    section_id=section.section_id,
                    name=parsed_recipe.name,
                    recipe_number=parsed_recipe.number,
                )

                self.db.add(recipe)
                self.db.flush()

                for parsed_sentence in parsed_recipe.sentences:
                    sentence = Sentence(
                        recipe_id=recipe.recipe_id,
                        sentence_number=parsed_sentence.number,
                    )

                    self.db.add(sentence)
                    self.db.flush()

                    for parsed_word in parsed_sentence.words:
                        word = word_cache.get(parsed_word.text)

                        if word is None:
                            word = Word(text=parsed_word.text)

                            self.db.add(word)
                            self.db.flush()

                            word_cache[parsed_word.text] = word

                        self.db.add(
                            WordOccurrence(
                                word_id=word.word_id,
                                sentence_id=sentence.sentence_id,
                                line_number=parsed_word.line_number,
                                position_in_line=parsed_word.position_in_line,
                                position_in_sentence=parsed_word.position_in_sentence,
                            )
                        )

        self.db.commit()
        self.db.refresh(document)

        return document

from sqlalchemy import select
from sqlalchemy.engine import RowMapping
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


class WordService:
    def __init__(self, db: Session):
        self.db = db
        self.file_manager = FileManager()

    def add(self, texts: list[str]) -> None:
        normalized_texts = {
            text.strip().lower()
            for text in texts
            if text.strip()
        }

        existing_texts = set(
            self.db.execute(
                select(Word.text)
                .where(Word.text.in_(normalized_texts))
            ).scalars().all()
        )

        new_words = [
            Word(text=text)
            for text in normalized_texts
            if text not in existing_texts
        ]

        self.db.add_all(new_words)
        self.db.flush()

   
    def get(
        self,
        word_ids: list[int] | None = None,
        texts: list[str] | None = None,
        document_ids: list[int] | None = None,
    ) -> list[Word]:
        query = select(Word)

        if word_ids is not None:
            query = query.where(Word.word_id.in_(word_ids))

        if texts is not None:
            texts = {
                text.strip().lower()
                for text in texts
                if text.strip()
            }

            query = query.where(Word.text.in_(texts))

        if document_ids is not None:
            query = (
                query
                .join(
                    WordOccurrence,
                    WordOccurrence.word_id == Word.word_id
                )
                .join(
                    Sentence,
                    Sentence.sentence_id == WordOccurrence.sentence_id
                )
                .join(
                    Recipe,
                    Recipe.recipe_id == Sentence.recipe_id
                )
                .join(
                    Section,
                    Section.section_id == Recipe.section_id
                )
                .where(Section.document_id.in_(document_ids))
                .distinct()
            )

        return self.db.execute(
            query.order_by(Word.text)
        ).scalars().all()

    def get_occurrences(
        self,
        words: list[str],
    ) -> list[RowMapping]:
        words = {
            word.strip().lower()
            for word in words
            if word.strip()
        }

        if not words:
            return []

        query = (
            select(
                Word.text.label("text"),
                WordOccurrence.occurrence_id,
                WordOccurrence.line_number,
                WordOccurrence.position_in_line,
                WordOccurrence.position_in_sentence,
                Sentence.sentence_number,
                Recipe.recipe_id,
                Recipe.name.label("recipe_name"),
                Section.name.label("section_name"),
                Document.document_id,
                Document.name.label("document_name"),
            )
            .join(
                WordOccurrence,
                WordOccurrence.word_id == Word.word_id
            )
            .join(
                Sentence,
                Sentence.sentence_id == WordOccurrence.sentence_id
            )
            .join(
                Recipe,
                Recipe.recipe_id == Sentence.recipe_id
            )
            .join(
                Section,
                Section.section_id == Recipe.section_id
            )
            .join(
                Document,
                Document.document_id == Section.document_id
            )
            .where(
                Word.text.in_(words)
            )
        )

        return self.db.execute(
            query.order_by(
                Word.text,
                Document.document_id,
                Recipe.recipe_id,
                Sentence.sentence_number,
                WordOccurrence.position_in_sentence,
            )
        ).mappings().all()

    def get_by_location(
        self,
        location_type: str,
        document_id: int | None = None,
        line_number: int | None = None,
        position_in_line: int | None = None,
        recipe_id: int | None = None,
        sentence_number: int | None = None,
        position_in_sentence: int | None = None,
    ) -> RowMapping | None:
        query = (
            select(
                Word.text.label("word"),
                Document.document_id,
                Document.name.label("document_name"),
                Section.name.label("section_name"),
                Recipe.recipe_id,
                Recipe.name.label("recipe_name"),
                Sentence.sentence_number,
                WordOccurrence.position_in_sentence,
                WordOccurrence.line_number,
                WordOccurrence.position_in_line,
            )
            .join(
                WordOccurrence,
                WordOccurrence.word_id == Word.word_id
            )
            .join(
                Sentence,
                Sentence.sentence_id == WordOccurrence.sentence_id
            )
            .join(
                Recipe,
                Recipe.recipe_id == Sentence.recipe_id
            )
            .join(
                Section,
                Section.section_id == Recipe.section_id
            )
            .join(
                Document,
                Document.document_id == Section.document_id
            )
        )

        if location_type == "physical":
            if (
                document_id is None
                or line_number is None
                or position_in_line is None
            ):
                raise ValueError(
                    "Physical location requires document_id, line_number and position_in_line"
                )

            query = query.where(
                Document.document_id == document_id,
                WordOccurrence.line_number == line_number,
                WordOccurrence.position_in_line == position_in_line,
            )

        elif location_type == "structural":
            if (
                recipe_id is None
                or sentence_number is None
                or position_in_sentence is None
            ):
                raise ValueError(
                    "Structural location requires recipe_id, sentence_number and position_in_sentence"
                )

            query = query.where(
                Recipe.recipe_id == recipe_id,
                Sentence.sentence_number == sentence_number,
                WordOccurrence.position_in_sentence == position_in_sentence,
            )

        else:
            raise ValueError(
                "location_type must be physical or structural"
            )

        return self.db.execute(query).mappings().first()

    def get_context(self, occurrence_id: int, lines: int = 2) -> dict[str, object]:
        row = self.db.execute(
            select(
                WordOccurrence.occurrence_id,
                WordOccurrence.line_number,
                Document.document_id,
                Document.file_name,
            )
            .join(
                Sentence,
                Sentence.sentence_id == WordOccurrence.sentence_id
            )
            .join(
                Recipe,
                Recipe.recipe_id == Sentence.recipe_id
            )
            .join(
                Section,
                Section.section_id == Recipe.section_id
            )
            .join(
                Document,
                Document.document_id == Section.document_id
            )
            .where(
                WordOccurrence.occurrence_id == occurrence_id
            )
        ).first()

        if not row:
            raise ValueError("Occurrence not found")

        file_lines = self.file_manager.read_lines(self.file_manager.directory / row.file_name)

        start = max(1, row.line_number - lines)
        end = min(
            len(file_lines),
            row.line_number + lines
        )

        context_lines = [
            {
                "line_number": number,
                "text": file_lines[number - 1],
            }
            for number in range(start, end + 1)
        ]

        return {
            "occurrence_id": row.occurrence_id,
            "document_id": row.document_id,
            "line_number": row.line_number,
            "lines": context_lines,
        }

    def index(
        self,
        word_ids: list[int] | None = None,
    ) -> list[dict[str, object]]:
        words = self.get(word_ids=word_ids)

        occurrences = self.get_occurrences(
            [word.text for word in words]
        )

        occurrences_by_word = {
            word.text: []
            for word in words
        }

        for occurrence in occurrences:
            occurrences_by_word[occurrence["text"]].append(
                dict(occurrence)
            )

        return [
            {
                "word": word.text,
                "count": len(
                    occurrences_by_word[word.text]
                ),
                "occurrences": occurrences_by_word[word.text],
            }
            for word in words
        ]

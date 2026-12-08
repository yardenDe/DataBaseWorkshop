from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.schemas import (
    DocumentStatisticsResponse,
    SentenceStatistics,
    UnitStatistics,
    WordFrequencyResponse,
)
from app.database.models import Document, Recipe, Section, Sentence, Word, WordOccurrence


class StatisticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_document_statistics(self, document_id: int) -> DocumentStatisticsResponse:
        document = self.db.get(Document, document_id)

        if not document:
            raise ValueError("Document not found")

        section_count = self.db.scalar(
            select(func.count(Section.section_id))
            .where(Section.document_id == document_id)
        )

        recipe_count = self.db.scalar(
            select(func.count(Recipe.recipe_id))
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
        )

        sentence_count = self.db.scalar(
            select(func.count(Sentence.sentence_id))
            .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
        )

        word_count = self.db.scalar(
            select(func.count(WordOccurrence.occurrence_id))
            .join(Sentence, Sentence.sentence_id == WordOccurrence.sentence_id)
            .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
        )

        unique_words = self.db.scalar(
            select(func.count(func.distinct(WordOccurrence.word_id)))
            .join(Sentence, Sentence.sentence_id == WordOccurrence.sentence_id)
            .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
        )

        sentence_rows = self.db.execute(
            select(
                Sentence.sentence_id,
                Sentence.recipe_id,
                Sentence.sentence_number,
                func.count(WordOccurrence.occurrence_id).label("words"),
                func.sum(func.length(Word.text)).label("characters"),
            )
            .join(WordOccurrence, WordOccurrence.sentence_id == Sentence.sentence_id)
            .join(Word, Word.word_id == WordOccurrence.word_id)
            .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
            .group_by(
                Sentence.sentence_id,
                Sentence.recipe_id,
                Sentence.sentence_number,
            )
            .order_by(Sentence.recipe_id, Sentence.sentence_number)
        ).mappings().all()

        recipe_rows = self.db.execute(
            select(
                Recipe.recipe_id.label("id"),
                Recipe.name,
                func.count(WordOccurrence.occurrence_id).label("words"),
                func.sum(func.length(Word.text)).label("characters"),
            )
            .join(Sentence, Sentence.recipe_id == Recipe.recipe_id)
            .join(WordOccurrence, WordOccurrence.sentence_id == Sentence.sentence_id)
            .join(Word, Word.word_id == WordOccurrence.word_id)
            .join(Section, Section.section_id == Recipe.section_id)
            .where(Section.document_id == document_id)
            .group_by(Recipe.recipe_id, Recipe.name)
            .order_by(Recipe.recipe_id)
        ).mappings().all()

        section_rows = self.db.execute(
            select(
                Section.section_id.label("id"),
                Section.name,
                func.count(WordOccurrence.occurrence_id).label("words"),
                func.sum(func.length(Word.text)).label("characters"),
            )
            .join(Recipe, Recipe.section_id == Section.section_id)
            .join(Sentence, Sentence.recipe_id == Recipe.recipe_id)
            .join(WordOccurrence, WordOccurrence.sentence_id == Sentence.sentence_id)
            .join(Word, Word.word_id == WordOccurrence.word_id)
            .where(Section.document_id == document_id)
            .group_by(Section.section_id, Section.name)
            .order_by(Section.section_id)
        ).mappings().all()

        return DocumentStatisticsResponse(
            document_id=document_id,
            sections=section_count,
            recipes=recipe_count,
            sentences=sentence_count,
            words=word_count,
            unique_words=unique_words,
            characters=sum(row["characters"] for row in section_rows),
            sentence_statistics=[
                SentenceStatistics(**row)
                for row in sentence_rows
            ],
            recipe_statistics=[
                UnitStatistics(**row)
                for row in recipe_rows
            ],
            section_statistics=[
                UnitStatistics(**row)
                for row in section_rows
            ],
        )

    def get_word_frequencies(self, document_id: int | None = None) -> list[WordFrequencyResponse]:
        query = (
            select(
                Word.text.label("word"),
                func.length(Word.text).label("characters"),
                func.count(WordOccurrence.occurrence_id).label("count"),
            )
            .join(WordOccurrence, WordOccurrence.word_id == Word.word_id)
        )

        if document_id is not None:
            query = (
                query
                .join(Sentence, Sentence.sentence_id == WordOccurrence.sentence_id)
                .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
                .join(Section, Section.section_id == Recipe.section_id)
                .where(Section.document_id == document_id)
            )

        rows = self.db.execute(
            query
            .group_by(Word.text)
            .order_by(func.count(WordOccurrence.occurrence_id).desc(), Word.text)
        ).mappings().all()

        return [
            WordFrequencyResponse(**row)
            for row in rows
        ]

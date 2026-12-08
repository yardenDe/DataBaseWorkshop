from sqlalchemy import exists, select
from sqlalchemy.orm import Session, aliased

from app.api.schemas import ExpressionOccurrenceResponse
from app.database.models import (
    Document,
    Expression,
    ExpressionWord,
    Recipe,
    Section,
    Sentence,
    Word,
    WordOccurrence,
)
from app.services.words import WordService


class ExpressionService:
    def __init__(self, db: Session):
        self.db = db
        self.word_service = WordService(db)

    def get_all(self) -> list[Expression]:
        return self.db.execute(
            select(Expression)
            .order_by(Expression.expression_id)
        ).scalars().all()

    def create(self, name: str) -> Expression:
        words = name.lower().split()

        if not words:
            raise ValueError("Expression must contain at least one word")

        self.word_service.add(words)

        stored_words = {
            word.text: word
            for word in self.word_service.get(texts=words)
        }

        expression = Expression(name=name.strip())

        self.db.add(expression)
        self.db.flush()

        self.db.add_all([
            ExpressionWord(
                expression_id=expression.expression_id,
                word_number=i,
                word_id=stored_words[word].word_id,
            )
            for i, word in enumerate(words, start=1)
        ])

        self.db.commit()
        self.db.refresh(expression)

        return expression

    def get_occurrences(self, expression_id: int) -> list[ExpressionOccurrenceResponse]:
        words = self.db.execute(
            select(Word.text)
            .join(
                ExpressionWord,
                ExpressionWord.word_id == Word.word_id,
            )
            .where(
                ExpressionWord.expression_id == expression_id
            )
            .order_by(ExpressionWord.word_number)
        ).scalars().all()

        if not words:
            raise ValueError("Expression not found")

        return self.search_occurrences(words)

    def search_occurrences(self, words: list[str]) -> list[ExpressionOccurrenceResponse]:
        words = [
            word.strip().lower()
            for word in words
            if word.strip()
        ]

        if not words:
            return []

        stored_words = {
            word.text: word
            for word in self.word_service.get(texts=words)
        }

        if any(word not in stored_words for word in words):
            return []

        word_ids = [
            stored_words[word].word_id
            for word in words
        ]

        first = aliased(WordOccurrence)

        query = (
            select(
                Document.document_id,
                Document.name.label("document_name"),
                Section.name.label("section_name"),
                Recipe.recipe_id,
                Recipe.name.label("recipe_name"),
                Sentence.sentence_number,
                first.position_in_sentence.label("start_position"),
                first.line_number,
            )
            .select_from(first)
            .join(
                Sentence,
                Sentence.sentence_id == first.sentence_id,
            )
            .join(
                Recipe,
                Recipe.recipe_id == Sentence.recipe_id,
            )
            .join(
                Section,
                Section.section_id == Recipe.section_id,
            )
            .join(
                Document,
                Document.document_id == Section.document_id,
            )
            .where(
                first.word_id == word_ids[0]
            )
        )

        for offset, word_id in enumerate(word_ids[1:], start=1):
            next_occurrence = aliased(WordOccurrence)

            query = query.where(
                exists(
                    select(1)
                    .where(
                        next_occurrence.sentence_id == first.sentence_id,
                        next_occurrence.position_in_sentence
                        == first.position_in_sentence + offset,
                        next_occurrence.word_id == word_id,
                    )
                )
            )

        rows = self.db.execute(query).all()

        return [
            ExpressionOccurrenceResponse(
                document_id=row.document_id,
                document_name=row.document_name,
                section=row.section_name,
                recipe_id=row.recipe_id,
                recipe_name=row.recipe_name,
                sentence_number=row.sentence_number,
                start_position=row.start_position,
                end_position=row.start_position + len(words) - 1,
                line_number=row.line_number,
            )
            for row in rows
        ]
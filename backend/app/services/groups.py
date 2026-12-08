from sqlalchemy import select
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import Group, Word, WordGroup
from app.services.words import WordService


class GroupService:
    def __init__(self, db: Session):
        self.db = db
        self.word_service = WordService(db)

    def get_all(self) -> list[Group]:
        return self.db.execute(
            select(Group)
            .order_by(Group.name)
        ).scalars().all()

    def create(self, name: str) -> Group:
        group = Group(name=name)

        self.db.add(group)

        try:
            self.db.commit()
            self.db.refresh(group)
            return group

        except IntegrityError:
            self.db.rollback()
            raise ValueError("Group already exists")

    def add_words(self, group_id: int, texts: list[str]) -> list[WordGroup]:
        group = self.db.get(Group, group_id)

        if not group:
            raise ValueError("Group not found")

        self.word_service.add(texts)
        words = self.word_service.get(texts=texts)

        existing_ids = set(
            self.db.execute(
                select(WordGroup.word_id)
                .where(WordGroup.group_id == group_id)
            ).scalars().all()
        )

        members = [
            WordGroup(
                group_id=group_id,
                word_id=word.word_id
            )
            for word in words
            if word.word_id not in existing_ids
        ]

        self.db.add_all(members)
        self.db.commit()

        return members

    def get_occurrences(self, group_id: int) -> list[RowMapping]:
        words = self._get_group_words(group_id)

        return self.word_service.get_occurrences(
            [word.text for word in words]
        )

    def get_index(self, group_id: int) -> list[dict[str, object]]:
        if not self.db.get(Group, group_id):
            raise ValueError("Group not found")

        word_ids = self.db.execute(
            select(WordGroup.word_id)
            .where(WordGroup.group_id == group_id)
        ).scalars().all()

        return self.word_service.index(
            word_ids=word_ids
        )

    def _get_group_words(self, group_id: int) -> list[Word]:
        if not self.db.get(Group, group_id):
            raise ValueError("Group not found")

        return self.db.execute(
            select(Word)
            .join(
                WordGroup,
                WordGroup.word_id == Word.word_id
            )
            .where(WordGroup.group_id == group_id)
            .order_by(Word.text)
        ).scalars().all()

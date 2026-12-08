from sqlalchemy import (
    Column,
    ForeignKey,
    Identity,
    Integer,
    String,
    UniqueConstraint,
)

from app.database.db import Base


class Document(Base):
    __tablename__ = "DOCUMENT"
    __table_args__ = (
        UniqueConstraint("file_name", name="uq_document_file_name"),
    )

    document_id = Column(Integer, Identity(start=1), primary_key=True)
    name = Column(String(300), nullable=False)
    author = Column(String(300))
    publication_year = Column(Integer)
    source = Column(String(500))
    file_name = Column(String(300), nullable=False)


class Section(Base):
    __tablename__ = "SECTION"
    __table_args__ = (
        UniqueConstraint("document_id", "section_number", name="uq_section_number"),
    )

    section_id = Column(Integer, Identity(start=1), primary_key=True)
    document_id = Column(
        Integer,
        ForeignKey("DOCUMENT.document_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(300), nullable=False)
    section_number = Column(Integer, nullable=False)


class Recipe(Base):
    __tablename__ = "RECIPE"
    __table_args__ = (
        UniqueConstraint("section_id", "recipe_number", name="uq_recipe_number"),
    )

    recipe_id = Column(Integer, Identity(start=1), primary_key=True)
    section_id = Column(
        Integer,
        ForeignKey("SECTION.section_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(300), nullable=False)
    recipe_number = Column(Integer, nullable=False)


class Sentence(Base):
    __tablename__ = "SENTENCE"
    __table_args__ = (
        UniqueConstraint("recipe_id", "sentence_number", name="uq_sentence_number"),
    )

    sentence_id = Column(Integer, Identity(start=1), primary_key=True)
    recipe_id = Column(
        Integer,
        ForeignKey("RECIPE.recipe_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sentence_number = Column(Integer, nullable=False)


class Word(Base):
    __tablename__ = "WORD"

    word_id = Column(Integer, Identity(start=1), primary_key=True, index=True)
    text = Column(String(200), nullable=False, unique=True, index=True)


class WordOccurrence(Base):
    __tablename__ = "WORD_OCCURRENCE"
    __table_args__ = (
        UniqueConstraint(
            "sentence_id",
            "position_in_sentence",
            name="uq_sentence_word_position",
        ),
    )

    occurrence_id = Column(Integer, Identity(start=1), primary_key=True)
    word_id = Column(
        Integer,
        ForeignKey("WORD.word_id"),
        nullable=False,
        index=True,
    )
    sentence_id = Column(
        Integer,
        ForeignKey("SENTENCE.sentence_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    line_number = Column(
        Integer,
        nullable=False,
        index=True
    )
    position_in_line = Column(Integer, nullable=False)
    position_in_sentence = Column(Integer, nullable=False)


class Group(Base):
    __tablename__ = "GROUPS"

    group_id = Column(Integer, Identity(start=1), primary_key=True)
    name = Column(String(200), nullable=False, unique=True)


class WordGroup(Base):
    __tablename__ = "WORD_GROUP"

    group_id = Column(
        Integer,
        ForeignKey("GROUPS.group_id", ondelete="CASCADE"),
        primary_key=True,
    )
    word_id = Column(
        Integer,
        ForeignKey("WORD.word_id", ondelete="CASCADE"),
        primary_key=True,
    )


class Expression(Base):
    __tablename__ = "EXPRESSION"

    expression_id = Column(Integer, Identity(start=1), primary_key=True)
    name = Column(String(500), nullable=False, unique=True)


class ExpressionWord(Base):
    __tablename__ = "EXPRESSION_WORD"

    expression_id = Column(
        Integer,
        ForeignKey("EXPRESSION.expression_id", ondelete="CASCADE"),
        primary_key=True,
    )
    word_number = Column(Integer, primary_key=True)
    word_id = Column(
        Integer,
        ForeignKey("WORD.word_id", ondelete="CASCADE"),
        nullable=False,
    )
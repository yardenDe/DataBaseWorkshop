from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    document_id: int
    name: str
    file_name: str


class DocumentResponse(BaseModel):
    document_id: int
    name: str
    author: str | None = None
    publication_year: int | None = None
    source: str | None = None
    file_name: str


class WordResponse(BaseModel):
    word_id: int
    text: str


class WordOccurrenceResponse(BaseModel):
    text: str
    occurrence_id: int
    line_number: int
    position_in_line: int
    position_in_sentence: int
    sentence_number: int
    recipe_id: int
    recipe_name: str
    section_name: str
    document_id: int
    document_name: str


class WordLocationResponse(BaseModel):
    word: str
    document_id: int
    document_name: str
    section_name: str
    recipe_id: int
    recipe_name: str
    sentence_number: int
    position_in_sentence: int
    line_number: int
    position_in_line: int


class ContextLine(BaseModel):
    line_number: int
    text: str


class WordContextResponse(BaseModel):
    occurrence_id: int
    document_id: int
    line_number: int
    lines: list[ContextLine]


class WordIndexResponse(BaseModel):
    word: str
    count: int
    occurrences: list[WordOccurrenceResponse]


class GroupCreate(BaseModel):
    name: str = Field(min_length=1)


class AddWords(BaseModel):
    words: list[str] = Field(min_length=1)


class GroupResponse(BaseModel):
    group_id: int
    name: str


class GroupWordResponse(BaseModel):
    group_id: int
    word_id: int


class ExpressionCreate(BaseModel):
    name: str = Field(min_length=1)


class ExpressionResponse(BaseModel):
    expression_id: int
    name: str


class ExpressionOccurrenceResponse(BaseModel):
    document_id: int
    document_name: str
    section: str
    recipe_id: int
    recipe_name: str
    sentence_number: int
    start_position: int
    end_position: int
    line_number: int


class UnitStatistics(BaseModel):
    id: int
    name: str | None = None
    words: int
    characters: int


class SentenceStatistics(BaseModel):
    sentence_id: int
    recipe_id: int
    sentence_number: int
    words: int
    characters: int


class DocumentStatisticsResponse(BaseModel):
    document_id: int
    sections: int
    recipes: int
    sentences: int
    words: int
    unique_words: int
    characters: int
    sentence_statistics: list[SentenceStatistics]
    recipe_statistics: list[UnitStatistics]
    section_statistics: list[UnitStatistics]


class WordFrequencyResponse(BaseModel):
    word: str
    characters: int
    count: int


class AprioriRuleResponse(BaseModel):
    antecedent: list[str]
    consequent: list[str]
    support: float
    confidence: float


class AprioriResponse(BaseModel):
    transactions: int
    rules: list[AprioriRuleResponse]

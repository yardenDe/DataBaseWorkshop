from dataclasses import dataclass
import re


TOKEN_RE = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*|[.!?]")


@dataclass
class TextLine:
    number: int
    text: str


@dataclass
class WordData:
    text: str
    line_number: int
    position_in_line: int
    position_in_sentence: int


@dataclass
class SentenceData:
    number: int
    words: list[WordData]


@dataclass
class RecipeData:
    name: str
    number: int
    sentences: list[SentenceData]


@dataclass
class SectionData:
    name: str
    number: int
    recipes: list[RecipeData]


@dataclass
class DocumentData:
    name: str
    author: str
    publication_year: int
    source: str
    file_name: str
    sections: list[SectionData]


class TextParser:
    def parse_document(
        self,
        text: str,
        file_name: str,
    ) -> DocumentData:
        lines = [
            TextLine(number, line)
            for number, line in enumerate(
                text.splitlines(),
                start=1,
            )
            if line.strip()
        ]

        metadata = {}
        expected_keys = ("NAME", "AUTHOR", "PUBLICATION_YEAR", "SOURCE")

        if len(lines) < len(expected_keys):
            raise ValueError("Missing document metadata")

        for line, key in zip(lines[:len(expected_keys)], expected_keys):
            value = line.text.strip()
            prefix = f"{key}:"

            if not value.startswith(prefix):
                raise ValueError(f"Expected {prefix}")

            metadata[key] = value[len(prefix):].strip()

            if not metadata[key]:
                raise ValueError(f"Empty {key}")

        return DocumentData(
            name=metadata["NAME"],
            author=metadata["AUTHOR"],
            publication_year=int(metadata["PUBLICATION_YEAR"]),
            source=metadata["SOURCE"],
            file_name=file_name,
            sections=self.parse_sections(lines[len(expected_keys):]),
        )

    @staticmethod
    def is_title(text: str) -> bool:
        text = text.strip()
        return bool(text) and any(char.isalpha() for char in text) and text.isupper()

   
    def parse_sections(self, lines: list[TextLine]) -> list[SectionData]:
        sections = []
        current_section = None
        current_recipe_lines = []

        for i, line in enumerate(lines):

            if not self.is_title(line.text):
                if not current_recipe_lines:
                    raise ValueError(f"Text outside recipe on line {line.number}")

                current_recipe_lines.append(line)
                continue

            # Finish the previous recipe
            if current_recipe_lines:
                current_section.recipes.append(
                    self.parse_recipe(
                        current_recipe_lines,
                        len(current_section.recipes) + 1,
                    )
                )
                current_recipe_lines = []

            # Check whether this is a section title
            next_is_title = (
                i + 1 < len(lines)
                and self.is_title(lines[i + 1].text)
            )

            if next_is_title:
                current_section = SectionData(
                    name=line.text.strip(),
                    number=len(sections) + 1,
                    recipes=[],
                )
                sections.append(current_section)

            else:
                if current_section is None:
                    raise ValueError(f"Recipe before section on line {line.number}")

                current_recipe_lines = [line]

                # Finish the last recipe
                if current_recipe_lines:
                    current_section.recipes.append(
                        self.parse_recipe(
                            current_recipe_lines,
                            len(current_section.recipes) + 1,
                        )
                    )

                if not sections or any(not section.recipes for section in sections):
                    raise ValueError("Missing section or recipes")

                return sections

    def parse_recipe(self, lines: list[TextLine], recipe_number: int) -> RecipeData:
        return RecipeData(
            name=lines[0].text.strip(),
            number=recipe_number,
            sentences=self.parse_sentences(lines[1:]),
        )

    def parse_sentences(self, lines: list[TextLine]) -> list[SentenceData]:
        sentences = []

        current_words = []

        for line in lines:
            for match in TOKEN_RE.finditer(line.text):
                token = match.group()

                if token in ".!?":
                    if current_words:
                        sentences.append(
                            SentenceData(
                                number=len(sentences) + 1,
                                words=current_words,
                            )
                        )

                        current_words = []

                    continue

                current_words.append(
                    WordData(
                        text=token.lower(),
                        line_number=line.number,
                        position_in_line=match.start() + 1,
                        position_in_sentence=len(current_words) + 1,
                    )
                )

        if current_words:
            sentences.append(
                SentenceData(
                    number=len(sentences) + 1,
                    words=current_words,
                )
            )

        return sentences
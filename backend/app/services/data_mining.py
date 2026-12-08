from collections import Counter
from itertools import combinations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import AprioriResponse, AprioriRuleResponse
from app.database.models import Recipe, Section, Sentence, Word, WordOccurrence


class DataMiningService:
    def __init__(self, db: Session):
        self.db = db

    def apriori(
        self,
        min_support: float,
        min_confidence: float,
        max_size: int,
        document_id: int | None = None,
    ) -> AprioriResponse:
        query = (
            select(
                Sentence.sentence_id,
                Word.text,
            )
            .join(WordOccurrence, WordOccurrence.sentence_id == Sentence.sentence_id)
            .join(Word, Word.word_id == WordOccurrence.word_id)
        )

        if document_id is not None:
            query = (
                query
                .join(Recipe, Recipe.recipe_id == Sentence.recipe_id)
                .join(Section, Section.section_id == Recipe.section_id)
                .where(Section.document_id == document_id)
            )

        rows = self.db.execute(
            query.order_by(Sentence.sentence_id)
        ).all()

        transactions = {}
        for row in rows:
            transactions.setdefault(row.sentence_id, set()).add(row.text)

        transactions = list(transactions.values())
        transaction_count = len(transactions)

        if transaction_count == 0:
            return AprioriResponse(transactions=0, rules=[])

        supports = {}

        single_counts = Counter(
            word
            for transaction in transactions
            for word in transaction
        )

        current = {
            frozenset([word])
            for word, count in single_counts.items()
            if count / transaction_count >= min_support
        }

        for itemset in current:
            supports[itemset] = single_counts[next(iter(itemset))] / transaction_count

        size = 2
        while current and size <= max_size:
            candidates = set()

            for left, right in combinations(current, 2):
                candidate = left | right
                if len(candidate) != size:
                    continue

                if all(
                    frozenset(subset) in current
                    for subset in combinations(candidate, size - 1)
                ):
                    candidates.add(candidate)

            counts = Counter()
            for transaction in transactions:
                for candidate in candidates:
                    if candidate.issubset(transaction):
                        counts[candidate] += 1

            current = {
                candidate
                for candidate, count in counts.items()
                if count / transaction_count >= min_support
            }

            for itemset in current:
                supports[itemset] = counts[itemset] / transaction_count

            size += 1

        rules = []

        for itemset, support in supports.items():
            if len(itemset) < 2:
                continue

            for antecedent_size in range(1, len(itemset)):
                for antecedent_tuple in combinations(itemset, antecedent_size):
                    antecedent = frozenset(antecedent_tuple)
                    consequent = itemset - antecedent

                    antecedent_support = supports.get(antecedent)
                    if not antecedent_support:
                        continue

                    confidence = support / antecedent_support

                    if confidence >= min_confidence:
                        rules.append(
                            AprioriRuleResponse(
                                antecedent=sorted(antecedent),
                                consequent=sorted(consequent),
                                support=round(support, 4),
                                confidence=round(confidence, 4),
                            )
                        )

        rules.sort(
            key=lambda rule: (-rule.confidence, -rule.support, rule.antecedent, rule.consequent)
        )

        return AprioriResponse(
            transactions=transaction_count,
            rules=rules,
        )

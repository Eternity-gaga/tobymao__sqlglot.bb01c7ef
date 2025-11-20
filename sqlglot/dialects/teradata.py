from __future__ import annotations

from sqlglot import exp, generator, parser
from sqlglot.dialects.dialect import Dialect
from sqlglot.tokens import TokenType


class Teradata(Dialect):
    class Parser(parser.Parser):
        CHARSET_TRANSLATORS = {'GRAPHIC_TO_KANJISJIS', 'GRAPHIC_TO_LATIN',
            'GRAPHIC_TO_UNICODE', 'GRAPHIC_TO_UNICODE_PadSpace',
            'KANJI1_KanjiEBCDIC_TO_UNICODE', 'KANJI1_KanjiEUC_TO_UNICODE',
            'KANJI1_KANJISJIS_TO_UNICODE', 'KANJI1_SBC_TO_UNICODE',
            'KANJISJIS_TO_GRAPHIC', 'KANJISJIS_TO_LATIN',
            'KANJISJIS_TO_UNICODE', 'LATIN_TO_GRAPHIC', 'LATIN_TO_KANJISJIS',
            'LATIN_TO_UNICODE', 'LOCALE_TO_UNICODE', 'UNICODE_TO_GRAPHIC',
            'UNICODE_TO_GRAPHIC_PadGraphic', 'UNICODE_TO_GRAPHIC_VarGraphic',
            'UNICODE_TO_KANJI1_KanjiEBCDIC', 'UNICODE_TO_KANJI1_KanjiEUC',
            'UNICODE_TO_KANJI1_KANJISJIS', 'UNICODE_TO_KANJI1_SBC',
            'UNICODE_TO_KANJISJIS', 'UNICODE_TO_LATIN', 'UNICODE_TO_LOCALE',
            'UNICODE_TO_UNICODE_FoldSpace', 'UNICODE_TO_UNICODE_Fullwidth',
            'UNICODE_TO_UNICODE_Halfwidth', 'UNICODE_TO_UNICODE_NFC',
            'UNICODE_TO_UNICODE_NFD', 'UNICODE_TO_UNICODE_NFKC',
            'UNICODE_TO_UNICODE_NFKD'}
        FUNCTION_PARSERS = {**parser.Parser.FUNCTION_PARSERS, 'TRANSLATE': lambda
            self: self._parse_translate(self.STRICT_CAST)}

        def _parse_translate(self, strict: bool) -> exp.Expression:
            """Parse Teradata TRANSLATE function with character set conversion"""
            this = self._parse_conjunction()
            self._match(TokenType.USING)
            charset = self._parse_id_var()
        
            if charset.upper() not in self.CHARSET_TRANSLATORS:
                self.raise_error(f"Invalid charset translator: {charset}")
            
            return exp.Translate(
                this=this,
                charset=exp.Literal.string(charset),
            )

        def _parse_update(self) -> exp.Expression:
            """Parse Teradata UPDATE statement with FROM before SET"""
            self._match(TokenType.UPDATE)
            this = self._parse_table(schema=True)
        
            from_ = None
            if self._match(TokenType.FROM):
                from_ = self._parse_table(schema=True)
            
            self._match(TokenType.SET)
            expressions = self._parse_csv(self._parse_equality)
        
            where = None
            if self._match(TokenType.WHERE):
                where = self._parse_conjunction()
            
            return exp.Update(
                this=this,
                expressions=expressions,
                from_=from_,
                where=where,
            )

    class Generator(generator.Generator):
        PROPERTIES_LOCATION = {
            **generator.Generator.PROPERTIES_LOCATION,  # type: ignore
            exp.PartitionedByProperty: exp.Properties.Location.POST_INDEX,
        }

        def partitionedbyproperty_sql(self, expression: exp.PartitionedByProperty) -> str:
            return f"PARTITION BY {self.sql(expression, 'this')}"

        # FROM before SET in Teradata UPDATE syntax
        # https://docs.teradata.com/r/Enterprise_IntelliFlex_VMware/Teradata-VantageTM-SQL-Data-Manipulation-Language-17.20/Statement-Syntax/UPDATE/UPDATE-Syntax-Basic-Form-FROM-Clause
        def update_sql(self, expression: exp.Update) -> str:
            this = self.sql(expression, "this")
            from_sql = self.sql(expression, "from")
            set_sql = self.expressions(expression, flat=True)
            where_sql = self.sql(expression, "where")
            sql = f"UPDATE {this}{from_sql} SET {set_sql}{where_sql}"
            return self.prepend_ctes(expression, sql)

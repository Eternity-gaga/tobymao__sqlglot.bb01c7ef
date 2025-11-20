from sqlglot import exp


def expand_multi_table_selects(expression):
    """
    Replace multiple FROM expressions with JOINs.

    Example:
        >>> from sqlglot import parse_one
        >>> expand_multi_table_selects(parse_one("SELECT * FROM x, y")).sql()
        'SELECT * FROM x CROSS JOIN y'
    """
    for select in expression.find_all(exp.Select):
        if not select.from_:
            continue
            
        from_ = select.from_
        if isinstance(from_, exp.From) and isinstance(from_.expressions[0], exp.Comma):
            tables = from_.expressions[0].expressions
            join = exp.Join(this=tables[0], kind="CROSS")
            current = join
            
            for table in tables[1:]:
                new_join = exp.Join(this=table, kind="CROSS")
                current.set("on", new_join)
                current = new_join
                
            select.set("from", exp.From(expressions=[join]))
            
    return expression

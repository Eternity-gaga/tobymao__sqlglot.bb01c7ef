from sqlglot.optimizer.scope import Scope, build_scope


def eliminate_ctes(expression):
    """
    Remove unused CTEs from an expression.

    Example:
        >>> import sqlglot
        >>> sql = "WITH y AS (SELECT a FROM x) SELECT a FROM z"
        >>> expression = sqlglot.parse_one(sql)
        >>> eliminate_ctes(expression).sql()
        'SELECT a FROM z'

    Args:
        expression (sqlglot.Expression): expression to optimize
    Returns:
        sqlglot.Expression: optimized expression
    """
    scope = build_scope(expression)
    if not scope or not scope.ctes:
        return expression

    # Get all referenced tables in the main query and CTEs
    referenced = set()
    for _, scope in scope.traverse():
        for source in scope.sources.values():
            if source.table:
                referenced.add(source.table)

    # Filter CTEs that are referenced
    ctes = expression.args.get("with")
    if ctes:
        new_ctes = [
            cte for cte in ctes.expressions
            if cte.alias in referenced
        ]
        if new_ctes:
            ctes.set("expressions", new_ctes)
        else:
            expression.args.pop("with")

    return expression

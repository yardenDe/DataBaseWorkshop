from __future__ import annotations

import pandas as pd
import streamlit as st
from api_client import APIClient


def render_expressions_view(docs_list: list[dict]) -> None:
    st.header("ניהול ואיתור ביטויים לשוניים")
    st.write("ביטוי לשוני הוא רצף של מילים המופיעות יחד באותו סדר (למשל: 'hot oven' או 'olive oil'). במסך זה תוכלו לבצע חיפוש מהיר של רצפי מילים, או לשמור ביטויים נפוצים לשימוש חוזר.")

    st.divider()


    st.subheader("⚡ 1. חיפוש מהיר של רצף מילים בטקסט")
    st.write("מעוניינים לאתר צירוף מילים ספציפי באופן חד פעמי? הקלידו אותו כאן:")
    direct_seq = st.text_input("הקלידו ביטוי לחיפוש מהיר:", placeholder="למשל: baking powder")
    
    if st.button("חפש הופעות בספרים", type="primary"):
        seq_words = [w.strip() for w in direct_seq.split() if w.strip()]
        if not seq_words:
            st.warning("נא להזין לפחות מילה אחת.")
        else:
            ok_ds, ds_list, elapsed_ds = APIClient.search_expression_occurrences(seq_words)
            if ok_ds:
                if ds_list:
                    st.success(f"מצוין! נמצאו {len(ds_list)} הופעות של הביטוי המבוקש.")
                    st.dataframe(pd.DataFrame(ds_list), use_container_width=True, hide_index=True)
                else:
                    st.info("הביטוי לא נמצא בספרים הקיימים במערכת.")
            else:
                st.error("שגיאה בביצוע החיפוש.")

    st.divider()


    st.subheader("➕ 2. שמירת ביטוי לשימוש קבוע")
    st.write("מצאתם ביטוי חשוב? תוכלו לשמור אותו במאגר המערכת לצורך גישה ומעקב עתידיים.")
    new_expr_name = st.text_input("הקלידו את הביטוי לשמירה:")
    if st.button("שמור ביטוי במערכת"):
        if not new_expr_name.strip():
            st.warning("יש להזין ביטוי חוקי שאינו ריק.")
        else:
            ok_ce, res_ce, _ = APIClient.create_expression(new_expr_name.strip())
            if ok_ce:
                st.success(f"הביטוי '{res_ce['name']}' נשמר בהצלחה במערכת.")
                st.rerun()
            else:
                st.error("שגיאה בשמירת הביטוי.")

    st.divider()

    ok_exp, expressions_list, _ = APIClient.get_expressions()
    if not ok_exp:
        expressions_list = []


    st.subheader("📋 3. איתור ביטויים שמורים")
    if not expressions_list:
        st.info("עדיין לא נשמרו ביטויים במערכת. תוכלו לשמור ביטוי בחלק הקודם.")
    else:
        st.write("להלן הביטויים שכבר נשמרו במערכת:")
        st.dataframe(pd.DataFrame(expressions_list), use_container_width=True, hide_index=True)
        
        st.write("בחרו ביטוי מתוך הרשימה השמורה כדי לשלוף את כל ההופעות שלו מהספרים:")
        selected_expr_id = st.selectbox(
            "בחירת ביטוי קיים:",
            options=[e["expression_id"] for e in expressions_list],
            format_func=lambda eid: next(
                (f"'{e['name']}'" for e in expressions_list if e["expression_id"] == eid),
                str(eid),
            ),
        )
        if st.button("שלוף הופעות של הביטוי הנבחר", type="primary"):
            ok_eo, expr_occ_list, elapsed_eo = APIClient.get_expression_occurrences(selected_expr_id)
            if ok_eo:
                if expr_occ_list:
                    st.success(f"נמצאו {len(expr_occ_list)} הופעות עבור הביטוי.")
                    st.dataframe(pd.DataFrame(expr_occ_list), use_container_width=True, hide_index=True)
                else:
                    st.info("הביטוי שמור במערכת אך הוא אינו מופיע בספרים הקיימים כרגע.")
            else:
                st.error("שגיאה בשליפת המופעים.")
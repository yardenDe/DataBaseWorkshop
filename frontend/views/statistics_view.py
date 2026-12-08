from __future__ import annotations

import pandas as pd
import streamlit as st
from api_client import APIClient


def render_statistics_view(docs_list: list[dict], doc_map: dict[int, dict]) -> None:
    st.header("נתונים סטטיסטיים וכריית מידע")
    st.write("במסך זה מתאפשרת תצוגה עשירה של מדדי תוכן מהספרים, וכן הפעלת אלגוריתמים חכמים לזיהוי קשרים חבויים בטקסט.")

    tab_doc_stats, tab_freq, tab_apriori = st.tabs([
        "סטטיסטיקות ומדדי מסמך",
        "התפלגות שכיחויות מילים",
        "כריית מידע (זיהוי חוקי קשר)",
    ])

    with tab_doc_stats:
        if not docs_list:
            st.info("אין מסמכים במערכת להצגת סטטיסטיקות. אנא העלו ספר תחילה.")
        else:
            stat_doc_id = st.selectbox(
                "בחרו ספר לצפייה בנתונים הסטטיסטיים שלו:",
                options=[d["document_id"] for d in docs_list],
                format_func=lambda x: doc_map[x]['name'],
            )

            ok_st, stats_data, elapsed_st = APIClient.get_document_statistics(stat_doc_id)
            if ok_st:
                sections_cnt = stats_data.get("sections", 0)
                recipes_cnt = stats_data.get("recipes", 0)
                sentences_cnt = stats_data.get("sentences", 0)
                words_cnt = stats_data.get("words", 0)
                unique_cnt = stats_data.get("unique_words", 0)
                chars_cnt = stats_data.get("characters", 0)

                st.subheader("מדדים כלליים")
                m1, m2, m3, m4, m5, m6 = st.columns(6)
                m1.metric("סה״כ פרקים", f"{sections_cnt:,}")
                m2.metric("סה״כ מתכונים", f"{recipes_cnt:,}")
                m3.metric("סה״כ משפטים", f"{sentences_cnt:,}")
                m4.metric("ספירת מילים", f"{words_cnt:,}")
                m5.metric("מילים ייחודיות", f"{unique_cnt:,}")
                m6.metric("ספירת תווים", f"{chars_cnt:,}")

                st.divider()
                col_sec, col_rec = st.columns(2)

                with col_sec:
                    st.subheader("פירוט רמת הפרקים")
                    sec_stats = stats_data.get("section_statistics", [])
                    if sec_stats:
                        st.dataframe(pd.DataFrame(sec_stats), use_container_width=True, hide_index=True)

                with col_rec:
                    st.subheader("פירוט רמת המתכונים")
                    rec_stats = stats_data.get("recipe_statistics", [])
                    if rec_stats:
                        st.dataframe(pd.DataFrame(rec_stats), use_container_width=True, hide_index=True)

                st.subheader("פירוט רמת המשפטים")
                sent_stats = stats_data.get("sentence_statistics", [])
                if sent_stats:
                    st.dataframe(pd.DataFrame(sent_stats), use_container_width=True, hide_index=True)
            else:
                st.error("שגיאה בשליפת הסטטיסטיקות מהשרת.")

    with tab_freq:
        st.subheader("המילים הנפוצות ביותר")
        freq_scope = st.selectbox(
            "בחרו עבור איזה תוכן תרצו לראות שכיחות מילים:",
            options=["ALL"] + [d["document_id"] for d in docs_list],
            format_func=lambda x: "כל הספרים במערכת" if x == "ALL" else doc_map[x]['name'],
        )
        doc_param = None if freq_scope == "ALL" else int(freq_scope)

        ok_fq, fq_data, elapsed_fq = APIClient.get_word_frequencies(document_id=doc_param)
        if ok_fq:
            if fq_data:
                df_freq = pd.DataFrame(fq_data)
                c_chart, c_tbl = st.columns([3, 2])
                with c_chart:
                    top_n = st.slider("בחרו כמה מילים להציג בגרף:", min_value=5, max_value=30, value=15)
                    df_top = df_freq.head(top_n).set_index("word")[["count"]]
                    st.bar_chart(df_top)
                with c_tbl:
                    st.dataframe(df_freq, use_container_width=True, hide_index=True)
            else:
                st.info("אין נתוני שכיחות להצגה.")
        else:
            st.error("שגיאה בשליפת שכיחויות המילים.")

    with tab_apriori:
        st.subheader("זיהוי חוקי קשר בין מילים (Apriori)")
        st.write("כלי זה סורק את המשפטים בספרים ומאתר מילים שנוטות להופיע יחד באותו משפט מעבר לספים שתגדירו.")

        ap_scope = st.selectbox(
            "הפעלת האלגוריתם על:",
            options=["ALL"] + [d["document_id"] for d in docs_list],
            format_func=lambda x: "כל הספרים" if x == "ALL" else doc_map[x]['name'],
        )

        ap_c1, ap_c2, ap_c3 = st.columns(3)
        with ap_c1:
            min_sup = st.number_input("סף תמיכה מינימלי:", min_value=0.01, max_value=1.0, value=0.1, step=0.01)
        with ap_c2:
            min_conf = st.number_input("רמת סמך מינימלית:", min_value=0.05, max_value=1.0, value=0.5, step=0.05)
        with ap_c3:
            max_sz = st.number_input("מספר מילים מקסימלי לקשר:", min_value=2, max_value=5, value=3, step=1)

        if st.button("🚀 הפעל סריקת קשרים", type="primary", use_container_width=True):
            ap_doc_id = None if ap_scope == "ALL" else int(ap_scope)
            ok_ap, ap_res, elapsed_ap = APIClient.get_apriori(
                min_support=float(min_sup),
                min_confidence=float(min_conf),
                max_size=int(max_sz),
                document_id=ap_doc_id,
            )
            if ok_ap:
                tx_count = ap_res.get("transactions", 0)
                rules = ap_res.get("rules", [])
                st.success(
                    f"הסריקה הושלמה! נבחנו {tx_count} משפטים, ונמצאו {len(rules)} קשרים חזקים."
                )
                if rules:
                    formatted_rules = [
                        {
                            "אם מופיעה המילה": ", ".join(r["antecedent"]),
                            "קיימת סבירות גבוהה שתופיע גם המילה": ", ".join(r["consequent"]),
                            "אחוז תמיכה": r["support"],
                            "רמת סמך": r["confidence"],
                        }
                        for r in rules
                    ]
                    st.dataframe(pd.DataFrame(formatted_rules), use_container_width=True, hide_index=True)
                else:
                    st.info("לא נמצאו קשרים העומדים בספים שהוגדרו. נסו להקטין מעט את הערכים.")
            else:
                st.error("שגיאה בהפעלת האלגוריתם.")
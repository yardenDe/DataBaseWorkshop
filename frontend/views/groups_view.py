from __future__ import annotations

import pandas as pd
import streamlit as st
from api_client import APIClient


def render_groups_view(docs_list: list[dict]) -> None:
    st.header("ניהול קבוצות מילים והפקת דוחות")
    st.write("במסך זה תוכלו לאגד מילים שונות תחת קבוצה אחת (למשל 'תבלינים' או 'מוצרי חלב'), וליצור עבורן אינדקס מרוכז המשקף את כל ההופעות שלהן יחד.")

    ok_grp, groups_list, _ = APIClient.get_groups()
    if not ok_grp:
        groups_list = []

    g_col1, g_col2 = st.columns([1, 1])

    with g_col1:
        st.subheader("➕ יצירת קבוצה חדשה")
        new_group_name = st.text_input("העניקו שם לקבוצה (למשל: Spices, Dairy, Baking):")
        if st.button("שמור קבוצה", type="primary", use_container_width=True):
            if not new_group_name.strip():
                st.warning("שם הקבוצה אינו יכול להיות ריק.")
            else:
                ok_cg, res_cg, _ = APIClient.create_group(new_group_name.strip())
                if ok_cg:
                    st.success(f"הקבוצה '{res_cg['name']}' נוצרה בהצלחה!")
                    st.rerun()
                else:
                    st.error("אירעה שגיאה ביצירת הקבוצה.")

        st.divider()
        st.subheader("📋 רשימת הקבוצות במערכת")
        if groups_list:
            st.dataframe(pd.DataFrame(groups_list), use_container_width=True, hide_index=True)
        else:
            st.info("עדיין לא הוגדרו קבוצות במערכת.")

    with g_col2:
        st.subheader("🔗 הוספת מילים לקבוצה")
        if not groups_list:
            st.info("כדי לשייך מילים, יש ליצור קבוצה תחילה.")
        else:
            selected_grp_id = st.selectbox(
                "בחרו לאיזו קבוצה ברצונכם להוסיף מילים:",
                options=[g["group_id"] for g in groups_list],
                format_func=lambda gid: next(
                    (f"{g['name']} (מזהה: {g['group_id']})" for g in groups_list if g["group_id"] == gid),
                    str(gid),
                ),
            )

            _, all_db_words, _ = APIClient.get_words()
            db_word_options = [w["text"] for w in all_db_words] if isinstance(all_db_words, list) else []

            selected_from_db = st.multiselect(
                "בחירה מתוך אוצר המילים הקיים:",
                options=db_word_options,
            )

            manual_words_str = st.text_input(
                "או הקלדה ידנית (הפרידו מילים בפסיקים):",
                "",
            )

            if st.button("שייך מילים לקבוצה", type="primary", use_container_width=True):
                manual_list = [w.strip().lower() for w in manual_words_str.split(",") if w.strip()]
                combined_words = list(dict.fromkeys(selected_from_db + manual_list))

                if not combined_words:
                    st.warning("אנא בחרו או הקלידו לפחות מילה אחת.")
                else:
                    ok_addw, res_addw, _ = APIClient.add_words_to_group(selected_grp_id, combined_words)
                    if ok_addw:
                        st.success("המילים שויכו לקבוצה בהצלחה!")
                    else:
                        st.error("אירעה שגיאה בשיוך המילים.")

    st.divider()
    st.subheader("🖨️ הפקת דוחות לקבוצה (אינדקס מרוכז)")

    if not groups_list:
        return

    rep_grp_id = st.selectbox(
        "בחרו קבוצה שעבורה תרצו להפיק דוח אינדקס:",
        options=[g["group_id"] for g in groups_list],
        key="rep_grp_select",
        format_func=lambda gid: next(
            (f"{g['name']}" for g in groups_list if g["group_id"] == gid),
            str(gid),
        ),
    )

    btn_c1, btn_c2 = st.columns(2)
    with btn_c1:
        show_idx = st.button("📑 פתיחת דוח אינדקס מילים", type="primary", use_container_width=True)
    with btn_c2:
        show_occ = st.button("🔎 פתיחת רשימת כל המופעים בספרים", use_container_width=True)

    if show_idx:
        ok_gi, gi_data, elapsed_gi = APIClient.get_group_index(rep_grp_id)
        if ok_gi:
            if gi_data:
                summary_df = pd.DataFrame([{"word": item["word"], "count": item["count"]} for item in gi_data])
                st.write("**סיכום שכיחויות עבור מילות הקבוצה:**")
                st.dataframe(summary_df, use_container_width=True, hide_index=True)

                flat_rows = []
                for item in gi_data:
                    for occ in item.get("occurrences", []):
                        flat_rows.append(occ)

                if flat_rows:
                    df_flat = pd.DataFrame(flat_rows)
                    st.write("**פירוט מלא של כל המיקומים:**")
                    st.dataframe(df_flat, use_container_width=True, hide_index=True)

                    csv_bytes = df_flat.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="📥 הורדת הדוח לקובץ",
                        data=csv_bytes,
                        file_name=f"group_{rep_grp_id}_report.csv",
                        mime="text/csv",
                    )
            else:
                st.info("הקבוצה נטולת מילים או שהמילים אינן מופיעות בטקסטים.")
        else:
            st.error("שגיאה בהפקת הדוח.")

    if show_occ:
        ok_go, go_data, elapsed_go = APIClient.get_group_occurrences(rep_grp_id)
        if ok_go:
            if go_data:
                df_occ = pd.DataFrame(go_data)
                st.success(f"נמצאו {len(df_occ)} אזכורים לכלל מילות הקבוצה.")
                st.dataframe(df_occ, use_container_width=True, hide_index=True)
            else:
                st.info("לא נמצאו הופעות בטקסט עבור מילות הקבוצה.")
        else:
            st.error("שגיאה בהפקת רשימת המופעים.")
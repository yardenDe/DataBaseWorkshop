from __future__ import annotations

import pandas as pd
import streamlit as st
from api_client import APIClient


def render_words_view(docs_list: list[dict], doc_map: dict[int, dict]) -> None:
    st.header("אינדקס מילים, חיפוש והצגת הקשר")
    st.write("כאן תוכלו לחקור את אוצר המילים של ספרי המתכונים, לאתר מילים ספציפיות, ולדפדף בהקשר שבו הן מופיעות.")

    # שימוש בלשוניות נקיות וברורות ללא מושגים טכניים
    sub_list, sub_index, sub_kwic, sub_loc = st.tabs([
        "רשימת המילים",
        "אינדקס מיקומים מלא",
        "חיפוש ודפדוף בהקשר",
        "איתור מילה לפי מיקום",
    ])

    with sub_list:
        st.subheader("רשימת המילים המלאה")
        scope_mode = st.radio(
            "בחר את היקף התצוגה:",
            options=["כל המסמכים במערכת", "סינון לפי ספרים נבחרים"],
            horizontal=True,
        )

        words_data = []

        if scope_mode == "כל המסמכים במערכת":
            ok_w, res_w, elapsed_w = APIClient.get_words()
            if ok_w:
                words_data = res_w
            else:
                st.error("שגיאה בשליפת המילים.")
        else:
            if not docs_list:
                st.info("אין כרגע מסמכים במערכת.")
            else:
                selected_doc_ids = st.multiselect(
                    "בחר ספר אחד או יותר:",
                    options=[d["document_id"] for d in docs_list],
                    default=[docs_list[0]["document_id"]],
                    format_func=lambda x: doc_map[x]['name'],
                )
                if selected_doc_ids:
                    ok_w, res_w, elapsed_w = APIClient.get_words(document_ids=selected_doc_ids)
                    if ok_w:
                        words_data = res_w
                    else:
                        st.error("שגיאה בשליפת המילים למסמכים אלו.")

        if words_data:
            st.caption(f"סה״כ מילים ייחודיות ברשימה: {len(words_data)}")
            df_words = pd.DataFrame(words_data)
            quick_filter = st.text_input("חיפוש מהיר של מילה מתוך הרשימה:", "")
            if quick_filter.strip():
                df_words = df_words[df_words["text"].str.contains(quick_filter.strip().lower(), na=False)]
            st.dataframe(df_words, use_container_width=True, hide_index=True)

    with sub_index:
        st.subheader("אינדקס מילים ומיקומים מפורט")
        st.markdown("כלי זה מייצר עבורכם טבלה המרכזת כל מילה ואת הכמות הכללית שלה, לצד פירוט של כל המיקומים המדויקים שבהם היא מופיעה (באיזה מתכון, שורה ומשפט).")

        if st.button("📥 הפק אינדקס מלא", type="primary"):
            with st.spinner("האינדקס מופק כעת, אנא המתן..."):
                ok_idx, idx_data, elapsed_idx = APIClient.get_words_index()
                if ok_idx:
                    st.session_state.full_word_index = idx_data
                    st.toast("האינדקס הוכן בהצלחה.")
                else:
                    st.error("אירעה שגיאה בבניית האינדקס.")

        idx_list = st.session_state.get("full_word_index", [])
        if idx_list:
            summary_rows = [{"word": item["word"], "count": item["count"]} for item in idx_list]
            st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

            selected_idx_word = st.selectbox(
                "בחר מילה מהאינדקס לצפייה בכל המיקומים שלה:",
                options=[item["word"] for item in idx_list],
            )
            word_entry = next((item for item in idx_list if item["word"] == selected_idx_word), None)
            if word_entry and word_entry.get("occurrences"):
                st.write(f"**פירוט המופעים עבור המילה '{selected_idx_word}':**")
                st.dataframe(pd.DataFrame(word_entry["occurrences"]), use_container_width=True, hide_index=True)

    with sub_kwic:
        st.subheader("חיפוש מופעים והצגת השורות מהספר")
        s_col1, s_col2, s_col3 = st.columns([3, 1, 1])
        with s_col1:
            search_input = st.text_input(
                "הקלד מילה לחיפוש (למשל: butter, salt):",
                value="butter",
            )
        with s_col2:
            window_lines = st.number_input("שורות הקשר (לפני ואחרי):", min_value=0, max_value=10, value=2)
        with s_col3:
            st.write("")
            st.write("")
            do_search = st.button("🔎 חפש עכשיו", type="primary", use_container_width=True)

        if do_search:
            words_to_search = [w.strip() for w in search_input.replace(",", " ").split() if w.strip()]
            if not words_to_search:
                st.warning("נא להזין מילה לחיפוש.")
            else:
                ok_s, s_res, elapsed_s = APIClient.get_word_occurrences(words_to_search)
                if ok_s:
                    st.session_state.word_search_results = s_res
                    st.session_state.kwic_index = 0
                    st.session_state.last_searched_word = ", ".join(words_to_search)
                else:
                    st.error("אירעה שגיאה בחיפוש.")

        results = st.session_state.get("word_search_results", [])
        if results:
            st.success(
                f"נמצאו {len(results)} מופעים עבור המילה שבחרתם."
            )

            st.divider()
            st.subheader("📖 דפדוף בתוצאות החיפוש")

            curr_idx = st.session_state.get("kwic_index", 0)
            if curr_idx >= len(results):
                curr_idx = 0
                st.session_state.kwic_index = 0

            occ = results[curr_idx]

            nav_c1, nav_c2, nav_c3 = st.columns([1, 2, 1])
            with nav_c1:
                if st.button("⏮️ למופע הקודם", disabled=(curr_idx == 0), use_container_width=True):
                    st.session_state.kwic_index -= 1
                    st.rerun()
            with nav_c2:
                selected_jump = st.selectbox(
                    "קפיצה מהירה למופע מסוים:",
                    options=list(range(len(results))),
                    index=curr_idx,
                    format_func=lambda i: (
                        f"תוצאה {i+1} מתוך {len(results)} | "
                        f"{results[i]['document_name']} - {results[i]['recipe_name']}"
                    ),
                    label_visibility="collapsed"
                )
                if selected_jump != curr_idx:
                    st.session_state.kwic_index = selected_jump
                    st.rerun()
            with nav_c3:
                if st.button("למופע הבא ⏭️", disabled=(curr_idx >= len(results) - 1), use_container_width=True):
                    st.session_state.kwic_index += 1
                    st.rerun()

            st.info(
                f"📌 **מיקום המופע:** "
                f"ספר: {occ['document_name']} | "
                f"פרק: {occ['section_name']} | "
                f"מתכון: {occ['recipe_name']} | "
                f"משפט מספר {occ['sentence_number']} | "
                f"שורה בקובץ: {occ['line_number']}"
            )

            ok_ctx, ctx_data, _ = APIClient.get_word_context(
                occurrence_id=occ["occurrence_id"],
                lines=int(window_lines),
            )
            if ok_ctx and ctx_data.get("lines"):
                formatted_lines = []
                target_word_lower = occ["text"].lower()
                for line_obj in ctx_data["lines"]:
                    line_num = line_obj["line_number"]
                    line_text = line_obj["text"]
                    prefix = "👉 " if line_num == occ["line_number"] else "   "
                    if line_num == occ["line_number"]:
                        words_in_line = line_text.split(" ")
                        highlighted = [
                            f"<span class='kwic-highlight'>{w}</span>"
                            if target_word_lower in w.lower()
                            else w
                            for w in words_in_line
                        ]
                        line_html = " ".join(highlighted)
                    else:
                        line_html = line_text
                    formatted_lines.append(f"<b>{prefix}Line {line_num:04d}:</b> {line_html}")

                st.markdown(
                    f"<div class='kwic-box'>{'<br>'.join(formatted_lines)}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.warning("לא ניתן לטעון את שורות הטקסט מהספר.")

    with sub_loc:
        st.subheader("📍 איתור מילה לפי קואורדינטות")
        loc_type_label = st.radio(
            "בחר את סוג המיקום לאיתור:",
            options=[
                "מיקום מבני (לפי מספר מתכון, משפט ומיקום במשפט)",
                "מיקום פיזי (לפי מספר ספר, שורה ומיקום תו)",
            ],
            horizontal=True,
        )

        if loc_type_label.startswith("מיקום מבני"):
            c1, c2, c3 = st.columns(3)
            with c1:
                r_id = st.number_input("מזהה מתכון:", min_value=1, value=1, step=1)
            with c2:
                s_num = st.number_input("מספר משפט:", min_value=1, value=1, step=1)
            with c3:
                p_sent = st.number_input("מיקום מילה במשפט:", min_value=1, value=1, step=1)

            if st.button("🎯 אתר את המילה", type="primary"):
                ok_l, res_l, elapsed_l = APIClient.get_word_by_location(
                    location_type="structural",
                    recipe_id=int(r_id),
                    sentence_number=int(s_num),
                    position_in_sentence=int(p_sent),
                )
                if ok_l:
                    st.success(f"המילה שנמצאה היא: **'{res_l['word']}'**")
                else:
                    st.error("המילה לא נמצאה במיקום זה.")
        else:
            c1, c2, c3 = st.columns(3)
            with c1:
                d_id = st.number_input("מזהה מסמך:", min_value=1, value=1, step=1)
            with c2:
                l_num = st.number_input("מספר שורה בקובץ:", min_value=1, value=9, step=1)
            with c3:
                p_line = st.number_input("מיקום תו התחלתי בשורה:", min_value=1, value=1, step=1)

            if st.button("🎯 אתר את המילה", type="primary"):
                ok_l, res_l, elapsed_l = APIClient.get_word_by_location(
                    location_type="physical",
                    document_id=int(d_id),
                    line_number=int(l_num),
                    position_in_line=int(p_line),
                )
                if ok_l:
                    st.success(f"המילה שנמצאה היא: **'{res_l['word']}'**")
                else:
                    st.error("המילה לא נמצאה במיקום זה.")

from __future__ import annotations

import pandas as pd
import streamlit as st
from api_client import APIClient


def render_documents_view(docs_list: list[dict], doc_map: dict[int, dict]) -> None:
    st.header("טעינה, שליפה וניהול של ספרי מתכונים")
    st.write("במסך זה תוכלו להעלות ספרי מתכונים חדשים למערכת, ולחפש מסמכים קיימים לפי פרטי הספר או לפי מילים מתוך הטקסט.")

    col_up, col_prep = st.columns([1, 1])

    with col_up:
        st.subheader("📤 העלאת מסמך חדש")
        st.info("נא להעלות כל קובץ בנפרד.")
        uploaded_file = st.file_uploader(
            "בחר קובץ טקסט של ספר מתכונים",
            type=["txt"],
            help="הקובץ יעבור תהליך פירוק לאינדקס ולמתכונים באופן אוטומטי.",
        )

        if st.button("העלה וטען מסמך למערכת", type="primary", use_container_width=True):
            if uploaded_file is None:
                st.warning("אנא בחר קובץ לפני הלחיצה על העלאה.")
            else:
                with st.spinner("הקובץ נשלח כעת לעיבוד, פירוק למתכונים ויצירת אינדקס..."):
                    ok, res_data, elapsed = APIClient.upload_document(
                        uploaded_file.name, uploaded_file.getvalue()
                    )
                    if ok:
                        st.success(
                            f"המסמך '{res_data.get('name')}' (מזהה #{res_data.get('document_id')}) "
                            f"נטען בהצלחה תוך {elapsed:.2f} שניות!"
                        )
                        st.rerun()
                    else:
                        st.error(res_data)

    with col_prep:
        st.subheader("🛠️ מחולל קובץ מתכונים לדוגמה")
        with st.expander("הסבר על מבנה הקובץ"):
            st.markdown(
                """
                המערכת יודעת לקרוא ספרי מתכונים בצורה חכמה:
                היא מזהה אוטומטית את פרטי המידע בראש הקובץ (שם הספר, מחבר, שנת הוצאה ומקור), ולאחר מכן מזהה פרקים ומתכונים לפי שורות רווח ואותיות גדולות באנגלית – ללא צורך בסימונים מיוחדים.
                
                תוכלו לערוך את הטקסט למטה, להוריד אותו כקובץ, ולהעלות אותו בצד שמאל.
                """
            )
            b_name = st.text_input("שם הספר:", value="The Virginia Housewife")
            b_author = st.text_input("שם המחבר:", value="Mary Randolph")
            b_year = st.number_input("שנת הוצאה:", value=1860, step=1)
            b_source = st.text_input("מקור הספר:", value="Project Gutenberg")
            b_content = st.text_area(
                "תוכן הספר (פרקים ומתכונים):",
                height=220,
                value=(
                    "SOUPS\n\n"
                    "ASPARAGUS SOUP.\n\n"
                    "Take four large bunches of asparagus, scrape it nicely, cut off one inch\n"
                    "of the tops, and lay them in water, chop the stalks and put them on the\n"
                    "fire with a piece of bacon, a large onion cut up, and pepper and salt.\n\n"
                    "BEEF SOUP.\n\n"
                    "Take the hind shin of beef, cut off all the flesh off the leg-bone,\n"
                    "which must be taken away entirely, or the soup will be greasy.\n"
                ),
            )
            generated_txt = (
                f"NAME: {b_name}\n"
                f"AUTHOR: {b_author}\n"
                f"PUBLICATION_YEAR: {b_year}\n"
                f"SOURCE: {b_source}\n\n"
                f"{b_content}"
            )
            st.download_button(
                label="📥 הורד כקובץ מוכן להעלאה",
                data=generated_txt.encode("utf-8"),
                file_name="formatted_cookbook.txt",
                mime="text/plain",
                use_container_width=True,
            )

    st.divider()
    st.subheader("📚 מאגר המסמכים ושליפה מתקדמת")

    if not docs_list:
        st.info("אין כרגע מסמכים בבסיס הנתונים. העלו קובץ כדי להתחיל.")
        return

    search_mode = st.radio(
        "בחר שיטת סינון והצגה:",
        options=[
            "הצג את כל המסמכים הקיימים",
            "סינון לפי פרטי המסמך (מחבר, שנת הוצאה, וכו')",
            "שליפת מסמכים המכילים מילים מסוימות בטקסט",
        ],
        horizontal=True,
    )

    displayed_docs = docs_list

    if search_mode == "סינון לפי פרטי המסמך (מחבר, שנת הוצאה, וכו')":
        fc1, fc2, fc3, fc4, fc5 = st.columns(5)
        with fc1:
            f_id_str = st.text_input("מזהה מסמך:", "")
        with fc2:
            f_name = st.text_input("שם הספר:", "")
        with fc3:
            f_author = st.text_input("מחבר:", "")
        with fc4:
            f_year_str = st.text_input("שנת הוצאה:", "")
        with fc5:
            f_source = st.text_input("מקור:", "")

        if st.button("🔎 הפעל סינון", type="primary"):
            doc_id_val = int(f_id_str) if f_id_str.strip().isdigit() else None
            year_val = int(f_year_str) if f_year_str.strip().isdigit() else None
            ok_f, res_f, elapsed_f = APIClient.get_documents(
                document_id=doc_id_val,
                name=f_name.strip() or None,
                author=f_author.strip() or None,
                publication_year=year_val,
                source=f_source.strip() or None,
            )
            if ok_f:
                displayed_docs = res_f
                st.caption(f"נמצאו {len(displayed_docs)} מסמכים.")
            else:
                st.error("אירעה שגיאה בסינון המסמכים.")

    elif search_mode == "שליפת מסמכים המכילים מילים מסוימות בטקסט":
        words_query_str = st.text_input(
            "הזן מילים לחיפוש (ניתן להזין מספר מילים מופרדות בפסיק או רווח):",
            value="butter, salt",
        )
        if st.button("🔎 שלוף מסמכים מתאימים", type="primary"):
            raw_tokens = [w.strip() for w in words_query_str.replace(",", " ").split() if w.strip()]
            if not raw_tokens:
                st.warning("נא להזין לפחות מילה אחת לחיפוש.")
            else:
                ok_bw, res_bw, elapsed_bw = APIClient.get_documents(words=raw_tokens)
                if ok_bw:
                    displayed_docs = res_bw
                    st.caption(f"נמצאו {len(displayed_docs)} מסמכים המכילים מילים אלו.")
                else:
                    st.error("אירעה שגיאה בחיפוש.")

    if displayed_docs:
        st.dataframe(pd.DataFrame(displayed_docs), use_container_width=True, hide_index=True)
    else:
        st.warning("לא נמצאו מסמכים העונים לתנאי החיפוש.")

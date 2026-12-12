from .db import init_db, get_db
from .models import (
    get_or_create_user, update_user_profile, update_user_region, get_user,
    get_subjects, get_subject_by_id, add_subject,
    get_books_by_subject, get_books_by_subject_and_grade, get_book_by_id, search_books,
    add_book, delete_book, update_book, get_all_books, increment_book_downloads,
    get_questions_by_subject, get_all_questions_by_subject, get_questions_filtered,
    get_topics_by_subject_and_category, get_question_count_by_category,
    get_question_by_id, update_question, get_questions_paginated,
    add_question, delete_question,
    save_test_result, save_detailed_test_result, get_user_test_results,
    get_test_result_by_id, get_user_stats_summary,
    get_top_users, get_weekly_top_users, get_most_active_users, get_user_rank,
    get_subject_top_users, get_regions_leaderboard, get_region_top_users,
    get_best_test_results, get_user_full_ranks,
    get_daily_fact, add_daily_fact, get_daily_question, add_daily_question, record_daily_answer, has_user_answered_daily,
    get_or_create_daily_5_session, submit_daily_5_answer, get_daily_5_status,
    get_bot_statistics, save_contact_message, get_all_user_ids,
    is_user_subscribed_insta, set_user_subscribed_insta
)

__all__ = [
    "init_db", "get_db",
    "get_or_create_user", "update_user_profile", "update_user_region", "get_user",
    "get_subjects", "get_subject_by_id", "add_subject",
    "get_books_by_subject", "get_books_by_subject_and_grade", "get_book_by_id", "search_books",
    "add_book", "delete_book", "update_book", "get_all_books", "increment_book_downloads",
    "get_questions_by_subject", "get_all_questions_by_subject", "get_questions_filtered",
    "get_topics_by_subject_and_category", "get_question_count_by_category",
    "get_question_by_id", "update_question", "get_questions_paginated",
    "add_question", "delete_question",
    "save_test_result", "save_detailed_test_result", "get_user_test_results",
    "get_test_result_by_id", "get_user_stats_summary",
    "get_top_users", "get_weekly_top_users", "get_most_active_users", "get_user_rank",
    "get_subject_top_users", "get_regions_leaderboard", "get_region_top_users",
    "get_best_test_results", "get_user_full_ranks",
    "get_daily_fact", "add_daily_fact", "get_daily_question", "add_daily_question", "record_daily_answer", "has_user_answered_daily",
    "get_or_create_daily_5_session", "submit_daily_5_answer", "get_daily_5_status",
    "get_bot_statistics", "save_contact_message", "get_all_user_ids",
    "is_user_subscribed_insta", "set_user_subscribed_insta"
]

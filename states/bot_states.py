"""
FSM (Finite State Machine) holatlari.
"""

from aiogram.fsm.state import State, StatesGroup


class EditProfileStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_grade = State()


class SearchBookStates(StatesGroup):
    waiting_for_query = State()


class ContactStates(StatesGroup):
    waiting_for_message = State()


class QuizStates(StatesGroup):
    answering = State()


class InstagramVerifyStates(StatesGroup):
    waiting_for_proof = State()


# Admin uchun holatlar
class AdminAddBookStates(StatesGroup):
    waiting_for_subject = State()
    waiting_for_grade = State()
    waiting_for_title = State()
    waiting_for_desc = State()
    waiting_for_file = State()


class AdminEditBookStates(StatesGroup):
    waiting_for_new_title = State()
    waiting_for_new_grade = State()
    waiting_for_new_desc = State()
    waiting_for_new_file = State()


class AdminDeleteBookStates(StatesGroup):
    waiting_for_confirm = State()


class AdminAddQuestionStates(StatesGroup):
    waiting_for_grade = State()
    waiting_for_subject = State()
    waiting_for_category = State()
    waiting_for_chapter = State()
    waiting_for_topic = State()
    waiting_for_difficulty = State()
    waiting_for_source = State()
    waiting_for_question_text = State()
    waiting_for_option_a = State()
    waiting_for_option_b = State()
    waiting_for_option_c = State()
    waiting_for_option_d = State()
    waiting_for_correct_option = State()
    waiting_for_explanation = State()


class AdminEditQuestionStates(StatesGroup):
    waiting_for_new_grade = State()
    waiting_for_new_chapter = State()
    waiting_for_new_difficulty = State()
    waiting_for_new_source = State()
    waiting_for_new_text = State()
    waiting_for_new_option_a = State()
    waiting_for_new_option_b = State()
    waiting_for_new_option_c = State()
    waiting_for_new_option_d = State()
    waiting_for_new_correct = State()
    waiting_for_new_explanation = State()
    waiting_for_new_category = State()
    waiting_for_new_topic = State()


class AdminManageClassStates(StatesGroup):
    waiting_for_new_class_name = State()
    waiting_for_rename_class = State()


class AdminAddSubjectStates(StatesGroup):
    waiting_for_subject_name = State()
    waiting_for_subject_icon = State()


class AdminManageUnitStates(StatesGroup):
    waiting_for_chapter_name = State()
    waiting_for_topic_name = State()
    waiting_for_rename_unit = State()


class AdminBulkImportStates(StatesGroup):
    waiting_for_file = State()
    waiting_for_bulk_text_meta = State()
    waiting_for_bulk_text = State()


class AdminAddFactStates(StatesGroup):
    waiting_for_subject = State()
    waiting_for_title = State()
    waiting_for_content = State()


class AdminAddDailyQuestionStates(StatesGroup):
    waiting_for_text = State()
    waiting_for_option_a = State()
    waiting_for_option_b = State()
    waiting_for_option_c = State()
    waiting_for_option_d = State()
    waiting_for_correct = State()
    waiting_for_points = State()


class AdminBroadcastStates(StatesGroup):
    waiting_for_message = State()

import pandas as pd
import string
import sqlite3

class CreateKaggleSurveyDB:
    def __init__(self):
        survey_years = [2020, 2021, 2022]
        df_dict = dict()
        for survey_year in survey_years:
            file_path = f"data/kaggle_survey_{survey_year}_responses.csv"
            df = pd.read_csv(file_path, low_memory=False, skiprows=[1]) # skip the second row which contains question descriptions
            df = df.iloc[:, 1:] # remove the first column which is the time to finish the survey
            df_dict[survey_year, "responses"] = df # store the responses dataframe in the dictionary
            df = pd.read_csv(file_path, nrows=1)
            question_descriptions = df.values.ravel()
            question_descriptions = question_descriptions[1:]
            df_dict[survey_year, "question_descriptions"] = question_descriptions
        self.survey_years = survey_years
        self.df_dict = df_dict

    def tidy_2020_2021_data(self, survey_year: int) -> tuple:
        # 2020 與 2021 格式相同
        # 題號（Row 0）與題目（Row 1）有 2 類：
        # 單選題，Q1：What is your age (# years)?
        # 多選題，Q7_Part_1：What programming languages do you use on a regular basis? (Select all that apply) - Selected Choice - Python
        #        Q7_OTHER
        # 大題中有小題，Q26_A_Part_1：Which of the following cloud computing platforms do you use on a regular basis? (Select all that apply) - Selected Choice -  Amazon Web Services (AWS) 
        #             Q26_B_Part_1：Which of the following cloud computing platforms do you hope to become more familiar with in the next 2 years? - Selected Choice -  Amazon Web Services (AWS)
        question_indexes, question_types, question_descriptions = [], [], []
        column_names = self.df_dict[survey_year, "responses"].columns
        descriptions = self.df_dict[survey_year, "question_descriptions"]
        for column_name, question_description in zip(column_names, descriptions):
            column_name_split = column_name.split("_")
            question_description_split = question_description.split(" - ")
            if len(column_name_split) == 1:
                question_index = column_name_split[0]
                question_indexes.append(question_index)
                question_types.append("Multiple choice")
                question_descriptions.append(question_description_split[0])
            else:
                if column_name_split[1] in string.ascii_uppercase: # e.g., Q26_A_Part_1
                    question_index = column_name_split[0] + column_name_split[1] # Q26_A_Part_1 -> Q26A
                    question_indexes.append(question_index)
                else:
                    question_index = column_name_split[0] # e.g., Q7_Part_1 -> Q7
                    question_indexes.append(question_index)
                question_types.append("Multiple selection")
                question_descriptions.append(question_description_split[0]) # 把 " - Selected Choice - ..." 之後的內容去掉
        # 輸出表格1，題目，表格欄位（metadata）：
        # question_index,question_type,question_description,surveyed_in
        # 題目編號,題目類型,題目內容,受訪年份
        question_df = pd.DataFrame()
        question_df["question_index"] = question_indexes
        question_df["question_type"] = question_types
        question_df["question_description"] = question_descriptions
        question_df["surveyed_in"] = survey_year
        question_df = question_df.groupby(["question_index", "question_type", "question_description", "surveyed_in"]).count().reset_index()
        # 輸出表格2，回答，表格欄位（metadata）：
        # respondent_id,question_index,response,responded_in
        # 也就是：受訪者id,題目編號,回答,受訪年份
        response_df = self.df_dict[survey_year, "responses"]
        response_df.columns = question_indexes
        response_df_reset_index = response_df.reset_index() # reset index to get respondent_id -> 原始格式：row n 代表第 n 個受訪者的所有回答
        response_df_melted = pd.melt(response_df_reset_index, id_vars="index", var_name="question_index", value_name="response")
        # melt 會把本來很多個 column 的表格（寬格式）轉成很多個 row 的表格（長格式），
        # 也就是把每個受訪者的回答都拆成一列，並且把題目編號放在 question_index 欄位，回答放在 response 欄位
        # id_vars="index" 代表把 index 欄位保留，其他欄位都轉成 row
        # var_name="question_index" 代表把原本的 column name（題目編號）轉成 row 的 question_index 欄位
        # value_name="response" 代表把原本的 cell value（回答）轉成 row 的 response 欄位
        # e.g., 原本的表格：
        # index,Q1,Q2,Q3
        # 0,25,Yes,Python
        # 1,30,No,R
        # 轉成的表格：
        # index,question_index,response
        # 0,Q1,25
        # 0,Q2,Yes
        # 0,Q3,Python
        # 1,Q1,30
        # 1,Q2,No
        # 1,Q3,R
        response_df_melted["responded_in"] = survey_year
        response_df_melted = response_df_melted.rename(columns={"index": "respondent_id"})
        response_df_melted = response_df_melted.dropna().reset_index(drop=True)
        return question_df, response_df_melted

    def tidy_2022_data(self, survey_year: int) -> tuple:
        # 2022 沒有「大題中有小題」的情況，也就是不存在 Q26_A_Part_1 與 Q26_B_Part_1 的情況
        question_indexes, question_types, question_descriptions = [], [], []
        column_names = self.df_dict[survey_year, "responses"].columns
        descriptions = self.df_dict[survey_year, "question_descriptions"]
        for column_name, question_description in zip(column_names, descriptions):
            column_name_split = column_name.split("_")
            question_description_split = question_description.split(" - ")
            if len(column_name_split) == 1:
                question_types.append("Multiple choice")
            else:
                question_types.append("Multiple selection")
            question_index = column_name_split[0]
            question_indexes.append(question_index)
            question_descriptions.append(question_description_split[0]) # 把 " - Selected Choice - ..." 之後的內容去掉
        # 輸出表格1，題目，表格欄位（metadata）：
        # question_index,question_type,question_description,surveyed_in
        # 題目編號,題目類型,題目內容,受訪年份
        question_df = pd.DataFrame()
        question_df["question_index"] = question_indexes
        question_df["question_type"] = question_types
        question_df["question_description"] = question_descriptions
        question_df["surveyed_in"] = survey_year
        question_df = question_df.groupby(["question_index", "question_type", "question_description", "surveyed_in"]).count().reset_index()
        # 輸出表格2，回答，表格欄位（metadata）：
        # respondent_id,question_index,response,responded_in
        # 也就是：受訪者id,題目編號,回答,受訪年份
        response_df = self.df_dict[survey_year, "responses"]
        response_df.columns = question_indexes
        response_df_reset_index = response_df.reset_index() # reset index to get respondent_id -> 原始格式：row n 代表第 n 個受訪者的所有回答
        response_df_melted = pd.melt(response_df_reset_index, id_vars="index", var_name="question_index", value_name="response")
        response_df_melted["responded_in"] = survey_year
        response_df_melted = response_df_melted.rename(columns={"index": "respondent_id"})
        response_df_melted = response_df_melted.dropna().reset_index(drop=True)
        return question_df, response_df_melted

    def create_database(self):
        question_df = pd.DataFrame()
        response_df = pd.DataFrame()
        for survey_year in self.survey_years:
            if survey_year == 2022:
                q_df, r_df = self.tidy_2022_data(survey_year)
            else:
                q_df, r_df = self.tidy_2020_2021_data(survey_year)
            question_df = pd.concat([question_df, q_df], ignore_index=True)
            response_df = pd.concat([response_df, r_df], ignore_index=True)
        connection = sqlite3.connect("data/kaggle_survey.db")
        question_df.to_sql("questions", con=connection, if_exists="replace", index=False)
        response_df.to_sql("responses", con=connection, if_exists="replace", index=False)
        # create a view to aggregate responses by question and response
        cur = connection.cursor()
        drop_view_sql = """
        DROP VIEW IF EXISTS aggregated_responses;
        """
        create_view_sql = """
        CREATE VIEW aggregated_responses AS
        SELECT questions.surveyed_in,
               questions.question_index,
               questions.question_type,
               questions.question_description,
               responses.response,
               COUNT(responses.respondent_id) AS response_count
          FROM responses
          JOIN questions
            ON responses.question_index = questions.question_index AND
               responses.responded_in = questions.surveyed_in
         GROUP BY questions.surveyed_in,
                  questions.question_index,
                  responses.response; 
        """
        cur.execute(drop_view_sql)
        cur.execute(create_view_sql)
        connection.close()

create_kaggle_survey_db = CreateKaggleSurveyDB()
create_kaggle_survey_db.create_database()

"""
# 寫成 class 以前先試寫功能，確定功能正常後才集合成 class
# 以後就能方便管理資料與方法，避免使用全域變數，並且可以更容易地擴展功能
# 例如增加新的方法來處理不同年份的資料。
survey_years = [2020, 2021, 2022]
df_dict = dict()
for survey_year in survey_years:
    file_path = f"data/kaggle_survey_{survey_year}_responses.csv"
    df = pd.read_csv(file_path, low_memory=False, skiprows=[1]) # skip the second row which contains question descriptions
    df = df.iloc[:, 1:] # remove the first column which is the time to finish the survey
    df_dict[survey_year, "responses"] = df # store the responses dataframe in the dictionary
    df = pd.read_csv(file_path, nrows=1)
    question_descriptions = df.values.ravel()
    question_descriptions = question_descriptions[1:]
    df_dict[survey_year, "question_descriptions"] = question_descriptions

# 2020 與 2021 格式相同
# 題號（Row 0）與題目（Row 1）有 2 類：
# 單選題，Q1：What is your age (# years)?
# 多選題，Q7_Part_1：What programming languages do you use on a regular basis? (Select all that apply) - Selected Choice - Python
#        Q7_OTHER
# 大題中有小題，Q26_A_Part_1：Which of the following cloud computing platforms do you use on a regular basis? (Select all that apply) - Selected Choice -  Amazon Web Services (AWS) 
#             Q26_B_Part_1：Which of the following cloud computing platforms do you hope to become more familiar with in the next 2 years? - Selected Choice -  Amazon Web Services (AWS)

import string

survey_year = 2020
question_indexes, question_types, question_descriptions = [], [], []
column_names = df_dict[survey_year, "responses"].columns
descriptions = df_dict[survey_year, "question_descriptions"]
for column_name, question_description in zip(column_names, descriptions):
    column_name_split = column_name.split("_")
    question_description_split = question_description.split(" - ")
    if len(column_name_split) == 1:
        question_index = column_name_split[0]
        question_indexes.append(question_index)
        question_types.append("Multiple choice")
        question_descriptions.append(question_description_split[0])
    else:
        if column_name_split[1] in string.ascii_uppercase: # e.g., Q26_A_Part_1
            question_index = column_name_split[0] + column_name_split[1] # Q26_A_Part_1 -> Q26A
            question_indexes.append(question_index)
        else:
            question_index = column_name_split[0] # e.g., Q7_Part_1 -> Q7
            question_indexes.append(question_index)
        question_types.append("Multiple selection")
        question_descriptions.append(question_description_split[0]) # 把 " - Selected Choice - ..." 之後的內容去掉

# 表格欄位（metadata）：
# question_index,question_type,question_description,surveyed_in
# 題目編號,題目類型,題目內容,受訪年份
question_df = pd.DataFrame()
question_df["question_index"] = question_indexes
question_df["question_type"] = question_types
question_df["question_description"] = question_descriptions
question_df["surveyed_in"] = survey_year
question_df = question_df.groupby(["question_index", "question_type", "question_description", "surveyed_in"]).count().reset_index()

# 把表格的欄位（metadata）變成：
# respondent_id,question_index,response,responded_in
# 也就是：受訪者id,題目編號,回答,受訪年份
response_df = df_dict[survey_year, "responses"]
response_df.columns = question_indexes
response_df_reset_index = response_df.reset_index() # reset index to get respondent_id -> 原始格式：row n 代表第 n 個受訪者的所有回答
response_df_melted = pd.melt(response_df_reset_index, id_vars="index", var_name="question_index", value_name="response")
# melt 會把本來很多個 column 的表格（寬格式）轉成很多個 row 的表格（長格式），
# 也就是把每個受訪者的回答都拆成一列，並且把題目編號放在 question_index 欄位，回答放在 response 欄位
# id_vars="index" 代表把 index 欄位保留，其他欄位都轉成 row
# var_name="question_index" 代表把原本的 column name（題目編號）轉成 row 的 question_index 欄位
# value_name="response" 代表把原本的 cell value（回答）轉成 row 的 response 欄位
# e.g., 原本的表格：
# index,Q1,Q2,Q3
# 0,25,Yes,Python
# 1,30,No,R
# 轉成的表格：
# index,question_index,response
# 0,Q1,25
# 0,Q2,Yes
# 0,Q3,Python
# 1,Q1,30
# 1,Q2,No
# 1,Q3,R
response_df_melted["responded_in"] = survey_year
response_df_melted = response_df_melted.rename(columns={"index": "respondent_id"})
response_df_melted = response_df_melted.dropna().reset_index(drop=True)

# 2022 沒有「大題中有小題」的情況，也就是不存在 Q26_A_Part_1 與 Q26_B_Part_1 的情況
survey_year = 2022
question_indexes, question_types, question_descriptions = [], [], []
column_names = df_dict[survey_year, "responses"].columns
descriptions = df_dict[survey_year, "question_descriptions"]
for column_name, question_description in zip(column_names, descriptions):
    column_name_split = column_name.split("_")
    question_description_split = question_description.split(" - ")
    if len(column_name_split) == 1:
        question_types.append("Multiple choice")
    else:
        question_types.append("Multiple selection")
    question_index = column_name_split[0]
    question_indexes.append(question_index)
    question_descriptions.append(question_description_split[0]) # 把 " - Selected Choice - ..." 之後的內容去掉

question_df = pd.DataFrame()
question_df["question_index"] = question_indexes
question_df["question_type"] = question_types
question_df["question_description"] = question_descriptions
question_df["surveyed_in"] = survey_year
question_df = question_df.groupby(["question_index", "question_type", "question_description", "surveyed_in"]).count().reset_index()

response_df = df_dict[survey_year, "responses"]
response_df.columns = question_indexes
response_df_reset_index = response_df.reset_index() # reset index to get respondent_id -> 原始格式：row n 代表第 n 個受訪者的所有回答
response_df_melted = pd.melt(response_df_reset_index, id_vars="index", var_name="question_index", value_name="response")
response_df_melted["responded_in"] = survey_year
response_df_melted = response_df_melted.rename(columns={"index": "respondent_id"})
response_df_melted = response_df_melted.dropna().reset_index(drop=True)
"""
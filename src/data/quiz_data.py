# src/data/quiz_data.py

TA_QUIZ_DATA = {
    # ID 1 對應 Tiled 地圖上的 Object ID
    1: {
        "name": "Pop Quiz ! ! ! ",
        "questions": [
            {
                "q": "Who is our I2P professor",
                "options": ["Chou, Pai-Hsiang", "dyy"], 
                "answer": 0  # 正確答案的索引 (0 代表第一個)
            },
            {
                "q": "How to pass exam?",
                "options": ["Study Hard", "Sleep all day", "Ask ChatGPT"],
                "answer": 1
            },
            {
                "q": "Say my name",
                "options": ["tp6ru4z", "Heisenberg", "Ask ChatGPT"],
                "answer": 1
            },
            {
                "q": "How is this course?",
                "options": ["nice", "best course ever", "Ask ChatGPT"],
                "answer": 1
            }
        ],
        # 答錯或作弊時顯示的圖片 (請準備這張圖)
        "cheat_img": "assets/images/UI/midterm_dishonesty.png", 
        "fail_dialogue": "Get out!",
        "pass_dialogue": "Hmph. Barely passed. Here, take this and go."
    }
}
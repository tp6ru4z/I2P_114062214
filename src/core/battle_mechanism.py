import random

class BattleMechanism:
    # 屬性剋制表 (根據你的描述與寶可夢邏輯建立)
    # 攻擊方 -> {防守方: 倍率}
    TYPE_CHART = {
        "grass": {"water": 2.0, "ground": 2.0, "fire": 0.5, "fly": 0.5, "grass": 0.5},
        "fire":  {"grass": 2.0, "ice": 2.0, "water": 0.5, "fire": 0.5},
        "water": {"fire": 2.0, "ground": 2.0, "water": 0.5, "grass": 0.5},
        "ice":   {"grass": 2.0, "ground": 2.0, "fly": 2.0, "fire": 0.5, "water": 0.5, "ice": 0.5},
        "ground":{"fire": 2.0, "grass": 0.5, "fly": 0.0}, # 地面打不到飛行
        "fly":   {"grass": 2.0, "ice": 0.5},
        "normal":{} # 普通系
    }

    @staticmethod
    def get_type_effectiveness(attacker_type: str, defender_type: str) -> float:
        """取得屬性剋制倍率"""
        attacker_type = attacker_type.lower()
        defender_type = defender_type.lower()
        
        if attacker_type in BattleMechanism.TYPE_CHART:
            return BattleMechanism.TYPE_CHART[attacker_type].get(defender_type, 1.0)
        return 1.0

    @staticmethod
    def calculate_stats(static_data: dict, level: int):
        """
        計算怪物數值 (與商店邏輯同步)
        """
        base_hp = static_data.get("base_hp", 10)
        hp_rate = static_data.get("hp_rate", 2)
        base_atk = static_data.get("base_atk", 5)
        atk_rate = static_data.get("atk_rate", 1)
        
        max_hp = int(base_hp + (level - 1) * hp_rate)
        atk = int(base_atk + (level - 1) * atk_rate)
        
        return max_hp, atk

    @staticmethod
    def calculate_damage(attacker: dict, defender: dict, skill_power: int = 10):
        """
        計算傷害
        回傳: (傷害值, 效果敘述字串)
        """
        atk_val = attacker.get("atk", 10)
        atk_type = attacker.get("element", "normal")
        def_type = defender.get("element", "normal")
        
        # 基礎傷害公式 (簡單版)
        base_damage = atk_val 
        
        # 屬性加成
        multiplier = BattleMechanism.get_type_effectiveness(atk_type, def_type)
        
        # 隨機浮動 (0.85 ~ 1.0)
        variance = random.uniform(0.85, 1.0)
        
        final_damage = int(base_damage * multiplier * variance)
        if final_damage < 1: final_damage = 1
        
        effect_msg = ""
        if multiplier > 1.0:
            effect_msg = "It's Super Effective!"
        elif multiplier < 1.0 and multiplier > 0:
            effect_msg = "It's not very effective..."
        elif multiplier == 0:
            effect_msg = "It has no effect..."
            
        return final_damage, effect_msg
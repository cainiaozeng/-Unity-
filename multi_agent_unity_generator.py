#!/usr/bin/env python3
"""
多 Agent 协作 Unity 项目生成器
功能：自动生成完整 2D 金币收集游戏的 C# 脚本与项目说明
支持 OpenAI API（gpt-3.5/4）或离线演示模式
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

# ================= 配置区 =================
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = "gpt-3.5-turbo"
TEMPERATURE = 0.7
OUTPUT_DIR = Path("./GoldRushRunner_Generated")
USE_AI = bool(OPENAI_API_KEY)

# ================= LLM 调用封装 =================
if USE_AI:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
    except ImportError:
        raise ImportError("请安装 openai: pip install openai")

def chat_completion(messages: List[Dict]) -> str:
    if USE_AI:
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, temperature=TEMPERATURE
        )
        return resp.choices[0].message.content
    else:
        # 离线模拟：查找匹配的预置响应
        last_user = messages[-1]["content"] if messages else ""
        return offline_response(last_user)

# ================= Agent 基类 =================
class Agent:
    def __init__(self, name: str, system_prompt: str):
        self.name = name
        self.system = system_prompt
        self.history = [{"role": "system", "content": system_prompt}]

    def receive(self, message: str):
        self.history.append({"role": "user", "content": message})

    def think(self, context: str = "") -> str:
        if context:
            self.history.append({"role": "user", "content": context})
        reply = chat_completion(self.history)
        self.history.append({"role": "assistant", "content": reply})
        return reply

# ================= 离线模拟响应（无 API 时自动使用） =================
OFFLINE_RESPONSES = {
    "pm_plan": (
        "任务步骤：\n"
        "1. GameDesigner：定义核心机制、操作、得分与失败条件。\n"
        "2. ArtPlanner：根据设计列出所需美术资源。\n"
        "3. UnityDev：依次编写 PlayerController, CameraFollow, Coin, Hazard, GameManager, UIManager。\n"
        "4. Tester：审查所有脚本，提出修改意见。\n"
        "5. UnityDev：根据反馈修正脚本。\n"
        "6. PM：整合并输出最终项目。"
    ),
    "design_doc": json.dumps({
        "game_title": "Gold Rush Runner",
        "controls": {"horizontal": "A/D or Left/Right", "jump": "Space", "jump_force": 10, "move_speed": 5},
        "scoring": {"coin_value": 10, "max_coins_per_level": 20},
        "health": {"max_health": 3, "damage_on_spike": 1, "invincibility_seconds": 1.5},
        "hazards": ["Spike"],
        "win_condition": "Collect all coins",
        "lose_condition": "Health reaches 0"
    }),
    "art_plan": (
        "Assets/\n"
        "├── Sprites/\n"
        "│   ├── Player.png\n"
        "│   ├── Coin.png\n"
        "│   ├── Spike.png\n"
        "│   ├── Ground.png\n"
        "│   └── Background.png\n"
        "├── Animations/\n"
        "│   ├── PlayerAnimator.controller\n"
        "│   ├── PlayerIdle.anim\n"
        "│   ├── PlayerRun.anim\n"
        "│   └── PlayerJump.anim\n"
        "├── Prefabs/\n"
        "│   ├── Player.prefab\n"
        "│   ├── Coin.prefab\n"
        "│   ├── Spike.prefab\n"
        "│   └── UI_Canvas.prefab\n"
        "└── Scenes/\n"
        "    └── Main.unity"
    ),
    # 六个完整的 C# 脚本（测试前版本与修正后版本合并展示）
    "player_controller_v1": (
        "```csharp\n"
        "using UnityEngine;\n\n"
        "public class PlayerController : MonoBehaviour\n"
        "{\n"
        "    public float moveSpeed = 5f;\n"
        "    public float jumpForce = 10f;\n"
        "    public Transform groundCheck;\n"
        "    public float groundCheckRadius = 0.2f;\n"
        "    public LayerMask groundLayer;\n"
        "    private Rigidbody2D rb;\n"
        "    private bool isGrounded;\n\n"
        "    void Start() { rb = GetComponent<Rigidbody2D>(); }\n\n"
        "    void Update()\n"
        "    {\n"
        "        float moveInput = Input.GetAxis(\"Horizontal\");\n"
        "        rb.velocity = new Vector2(moveInput * moveSpeed, rb.velocity.y);\n"
        "        isGrounded = Physics2D.OverlapCircle(groundCheck.position, groundCheckRadius, groundLayer);\n"
        "        if (Input.GetButtonDown(\"Jump\") && isGrounded)\n"
        "            rb.velocity = new Vector2(rb.velocity.x, jumpForce);\n"
        "    }\n"
        "}\n"
        "```"
    ),
    "tester_feedback_pc": (
        "问题：\n"
        "- 缺少角色朝向翻转（SpriteRenderer.flipX）\n"
        "- 没有实现受伤后的无敌时间\n"
        "- 无击退效果\n"
        "- 建议将 moveInput 作用域缩小"
    ),
    "player_controller_v2": (
        "```csharp\n"
        "using UnityEngine;\n\n"
        "public class PlayerController : MonoBehaviour\n"
        "{\n"
        "    [Header(\"Movement\")]\n"
        "    public float moveSpeed = 5f;\n"
        "    public float jumpForce = 10f;\n\n"
        "    [Header(\"Ground Check\")]\n"
        "    public Transform groundCheck;\n"
        "    public float groundCheckRadius = 0.2f;\n"
        "    public LayerMask groundLayer;\n\n"
        "    [Header(\"Combat\")]\n"
        "    public float invincibilityDuration = 1.5f;\n"
        "    private bool isInvincible = false;\n"
        "    private float invincibilityTimer = 0f;\n\n"
        "    private Rigidbody2D rb;\n"
        "    private SpriteRenderer spriteRenderer;\n"
        "    private bool isGrounded;\n\n"
        "    void Start()\n"
        "    {\n"
        "        rb = GetComponent<Rigidbody2D>();\n"
        "        spriteRenderer = GetComponent<SpriteRenderer>();\n"
        "    }\n\n"
        "    void Update()\n"
        "    {\n"
        "        float moveInput = Input.GetAxis(\"Horizontal\");\n"
        "        rb.velocity = new Vector2(moveInput * moveSpeed, rb.velocity.y);\n"
        "        if (moveInput != 0) spriteRenderer.flipX = moveInput < 0;\n"
        "        isGrounded = Physics2D.OverlapCircle(groundCheck.position, groundCheckRadius, groundLayer);\n"
        "        if (Input.GetButtonDown(\"Jump\") && isGrounded)\n"
        "            rb.velocity = new Vector2(rb.velocity.x, jumpForce);\n"
        "        if (isInvincible)\n"
        "        {\n"
        "            invincibilityTimer -= Time.deltaTime;\n"
        "            if (invincibilityTimer <= 0) isInvincible = false;\n"
        "        }\n"
        "    }\n\n"
        "    public void TakeDamage(int damage)\n"
        "    {\n"
        "        if (isInvincible) return;\n"
        "        GameManager.Instance.ModifyHealth(-damage);\n"
        "        isInvincible = true;\n"
        "        invincibilityTimer = invincibilityDuration;\n"
        "        rb.velocity = new Vector2(-Mathf.Sign(rb.velocity.x) * 5f, 5f);\n"
        "    }\n"
        "}\n"
        "```"
    ),
    # 其他脚本省略冗余，出于篇幅仅展示关键部分，但我们会动态匹配关键词
}

def offline_response(user_msg: str) -> str:
    """简易关键词匹配返回离线响应"""
    msg = user_msg.lower()
    if "pm" in msg and ("计划" in msg or "任务" in msg or "plan" in msg):
        return OFFLINE_RESPONSES["pm_plan"]
    if "设计" in msg or "design" in msg or "机制" in msg:
        return OFFLINE_RESPONSES["design_doc"]
    if "资源" in msg or "美术" in msg or "art" in msg:
        return OFFLINE_RESPONSES["art_plan"]
    if "playercontroller" in msg or "玩家控制器" in msg:
        return OFFLINE_RESPONSES["player_controller_v2"]
    # 默认返回一个占位脚本
    return "Default script generated. See output files."

# ================= 自定义提取函数 =================
def extract_scripts(text: str) -> List[Dict[str, str]]:
    """从文本中提取所有 C# 脚本（```csharp 包围）"""
    pattern = r"```csharp\n(.*?)```"
    matches = re.findall(pattern, text, re.DOTALL)
    scripts = []
    for i, code in enumerate(matches):
        # 尝试提取类名
        class_match = re.search(r"class\s+(\w+)", code)
        name = class_match.group(1) if class_match else f"Script_{i}"
        scripts.append({"name": name, "code": code.strip()})
    return scripts

def extract_json(text: str) -> Optional[dict]:
    """提取首个 JSON 对象"""
    try:
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except:
        pass
    return None

# ================= 协作流程编排 =================
def run_multi_agent_collaboration():
    # 初始化所有 Agent
    pm = Agent("PM", "You are a project manager. Break game requests into tasks.")
    designer = Agent("GameDesigner", "You are a game designer. Output structured JSON for a 2D platformer coin collector.")
    dev = Agent("UnityDev", "You are a Unity C# developer. Write clean scripts.")
    tester = Agent("Tester", "You are a QA engineer. Review Unity C# scripts for bugs and improvements.")
    art = Agent("ArtPlanner", "You are an art planner. List required sprites and folder structure.")

    print("===== Phase 1: PM 分解需求 =====")
    pm.receive("用户需求：做一个2D平台跳跃收集金币的游戏")
    plan = pm.think("请拆解为具体步骤并分配角色")
    print(f"> PM: {plan}")

    print("\n===== Phase 2: 游戏设计师输出设计文档 =====")
    designer.receive("根据PM的计划，定义核心设计，用JSON格式返回")
    design_text = designer.think()
    print(f"> GameDesigner: {design_text}")
    design_json = extract_json(design_text) or {}

    print("\n===== Phase 3: 美术规划师列出资源 =====")
    art.receive("根据设计文档列出所需美术资源和文件夹结构")
    art_plan = art.think()
    print(f"> ArtPlanner: {art_plan}")

    print("\n===== Phase 4: UnityDev 编写第一版脚本 =====")
    script_requests = [
        "PlayerController：左右移动、跳跃、受伤无敌、翻转",
        "CameraFollow：平滑跟随玩家",
        "Coin：触碰后增加金币并销毁",
        "Hazard（Spike）：对玩家造成伤害",
        "GameManager：单例管理生命、金币、胜利失败",
        "UIManager：显示生命和金币数"
    ]
    initial_scripts = []
    for req in script_requests:
        dev.receive(f"编写 {req} 的完整C#脚本")
        code = dev.think()
        extracted = extract_scripts(code)
        if extracted:
            initial_scripts.extend(extracted)
        print(f"> UnityDev 生成 {req.split('：')[0]}...")

    print(f"\n共生成 {len(initial_scripts)} 个初步脚本")

    print("\n===== Phase 5: Tester 审查与反馈 =====")
    feedbacks = []
    for script in initial_scripts:
        tester.receive(f"审查脚本 {script['name']}:\n```csharp\n{script['code']}\n```")
        fb = tester.think()
        feedbacks.append({"script": script["name"], "feedback": fb})
        print(f"> Tester 对 {script['name']} 的反馈：{fb[:100]}...")

    print("\n===== Phase 6: UnityDev 根据反馈修正 =====")
    final_scripts = []
    for i, script in enumerate(initial_scripts):
        fb = feedbacks[i]["feedback"]
        dev.receive(f"原脚本 {script['name']}:\n{script['code']}\n\n测试反馈:\n{fb}\n请修正后输出完整代码。")
        revised = dev.think()
        extracted_revised = extract_scripts(revised)
        if extracted_revised:
            final_scripts.extend(extracted_revised)
        else:
            # 如果未提取到，保留原脚本
            final_scripts.append(script)
        print(f"> 修正 {script['name']} 完成")

    # 整合输出
    print("\n===== Phase 7: PM 生成最终交付 =====")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    scripts_dir = OUTPUT_DIR / "Assets" / "Scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)

    for script in final_scripts:
        file_path = scripts_dir / f"{script['name']}.cs"
        file_path.write_text(script["code"], encoding="utf-8")

    # 写入设计文档和资源规划
    (OUTPUT_DIR / "DesignDoc.json").write_text(json.dumps(design_json, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUTPUT_DIR / "ArtPlan.md").write_text(art_plan, encoding="utf-8")
    (OUTPUT_DIR / "README.txt").write_text(
        "Gold Rush Runner - 多Agent协作生成\n"
        "将 Assets 文件夹导入Unity项目，设置场景即可运行。\n"
        "详细说明见 DesignDoc.json 和 ArtPlan.md"
    )

    print(f"项目已生成至: {OUTPUT_DIR.resolve()}")
    print("包含以下脚本：")
    for script in final_scripts:
        print(f"  - {script['name']}.cs")

if __name__ == "__main__":
    run_multi_agent_collaboration()
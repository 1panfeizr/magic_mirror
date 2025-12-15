"""
AI模块测试演示脚本
测试人脸情绪识别、皮肤分析、语音识别和LLM对话
"""
import sys
import cv2
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from ai import EmotionRecognizer, SkinAnalyzer, VoiceRecognizer, LLMChat
from config import AI_CONFIG
from utils import setup_logger

# 设置日志
logger = setup_logger('test_ai', Path('data/logs'), 'DEBUG')


def test_emotion_recognition():
    """测试人脸情绪识别"""
    print("\n" + "="*60)
    print("测试人脸情绪识别")
    print("="*60)

    # 初始化识别器
    recognizer = EmotionRecognizer()

    # 打开摄像头
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return

    print("\n📹 按'q'退出, 按's'截图分析...")

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # 每3帧处理一次（提高性能）
        if frame_count % 3 == 0:
            # 分析情绪
            processed_frame, results = recognizer.process_video_frame(frame, draw=True)

            # 显示主导情绪
            if results:
                dominant_emotion = recognizer.get_dominant_emotion(results)
                cv2.putText(
                    processed_frame,
                    f"Emotion: {dominant_emotion}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (0, 255, 0),
                    2
                )

            cv2.imshow('Emotion Recognition', processed_frame)
        else:
            cv2.imshow('Emotion Recognition', frame)

        # 按键处理
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # 截图分析
            results = recognizer.analyze_frame(frame)
            print(f"\n📊 检测到 {len(results)} 个人脸:")
            for i, result in enumerate(results, 1):
                print(f"   人脸{i}: 情绪={result['emotion']}, 位置={result['face']}")

    cap.release()
    cv2.destroyAllWindows()


def test_skin_analysis():
    """测试皮肤状态分析"""
    print("\n" + "="*60)
    print("测试皮肤状态分析")
    print("="*60)

    # 初始化分析器
    analyzer = SkinAnalyzer()
    emotion_recognizer = EmotionRecognizer()

    # 打开摄像头
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return

    print("\n📹 按'q'退出, 按's'分析皮肤...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow('Skin Analysis', frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # 检测人脸
            faces = emotion_recognizer.detect_faces(frame)

            if faces:
                print(f"\n📊 检测到 {len(faces)} 个人脸，分析第一个:")

                # 提取第一个人脸
                x, y, w, h = faces[0]
                face_roi = frame[y:y+h, x:x+w]

                # 分析皮肤
                result = analyzer.analyze_skin(face_roi)

                print(f"   皮肤评分: {result['skin_score']} 分 ({result['level']})")
                print(f"   均匀度: {result['uniformity']:.1f}")
                print(f"   亮度: {result['brightness']:.1f}")
                print(f"   红润度: {result['redness']:.1f}")
                print(f"   光滑度: {result['smoothness']:.1f}")
                print(f"   建议: {result['suggestion']}")

                # 可视化皮肤掩码
                skin_vis = analyzer.visualize_skin_mask(face_roi)
                if skin_vis is not None:
                    cv2.imshow('Skin Mask', skin_vis)
            else:
                print("❌ 未检测到人脸")

    cap.release()
    cv2.destroyAllWindows()


def test_llm_chat():
    """测试DeepSeek大模型对话"""
    print("\n" + "="*60)
    print("测试DeepSeek大模型对话")
    print("="*60)

    # 初始化LLM
    llm = LLMChat(
        api_key=AI_CONFIG.get('DEEPSEEK_API_KEY'),
        base_url=AI_CONFIG.get('DEEPSEEK_BASE_URL'),
        model=AI_CONFIG.get('DEEPSEEK_MODEL')
    )

    status = llm.get_status()
    print(f"\n📊 LLM状态:")
    print(f"   可用: {status['available']}")
    print(f"   模型: {status['model']}")
    print(f"   API配置: {status['api_configured']}")

    if not status['api_configured']:
        print("\n⚠️ DeepSeek API未配置，跳过测试")
        print("   请在.env文件中配置 DEEPSEEK_API_KEY")
        return

    # 测试生成健康建议
    print("\n[测试1] 生成健康建议")
    suggestion = llm.generate_health_suggestion(
        temperature=25.0,
        humidity=60.0,
        body_temp=36.5,
        emotion='happy',
        skin_score=85
    )
    print(f"   建议: {suggestion}")

    # 测试对话
    print("\n[测试2] 问答对话")
    questions = [
        "早上起床后应该做什么运动？",
        "如何保持良好的皮肤状态？",
        "熬夜对健康有什么影响？"
    ]

    for question in questions:
        print(f"\n   Q: {question}")
        answer = llm.answer_question(question)
        print(f"   A: {answer}")

    llm.clear_history()


def test_combined_analysis():
    """测试综合分析（情绪+皮肤+LLM建议）"""
    print("\n" + "="*60)
    print("测试综合健康分析")
    print("="*60)

    # 初始化所有模块
    emotion_recognizer = EmotionRecognizer()
    skin_analyzer = SkinAnalyzer()
    llm = LLMChat(
        api_key=AI_CONFIG.get('DEEPSEEK_API_KEY'),
        base_url=AI_CONFIG.get('DEEPSEEK_BASE_URL'),
        model=AI_CONFIG.get('DEEPSEEK_MODEL')
    )

    # 打开摄像头
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("❌ 无法打开摄像头")
        return

    print("\n📹 按'q'退出, 按'空格'进行综合分析...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 实时显示人脸框和情绪
        processed_frame, emotion_results = emotion_recognizer.process_video_frame(frame, draw=True)
        cv2.imshow('Comprehensive Analysis', processed_frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord(' '):  # 空格键
            print("\n" + "-"*60)
            print("开始综合健康分析...")

            # 1. 情绪识别
            emotion_results = emotion_recognizer.analyze_frame(frame)
            dominant_emotion = emotion_recognizer.get_dominant_emotion(emotion_results) if emotion_results else None

            # 2. 皮肤分析
            faces = emotion_recognizer.detect_faces(frame)
            skin_result = None
            if faces:
                x, y, w, h = faces[0]
                face_roi = frame[y:y+h, x:x+w]
                skin_result = skin_analyzer.analyze_skin(face_roi)

            # 3. 显示分析结果
            print("\n📊 分析结果:")
            if dominant_emotion:
                print(f"   情绪: {dominant_emotion}")
            if skin_result:
                print(f"   皮肤评分: {skin_result['skin_score']} 分")
                print(f"   皮肤建议: {skin_result['suggestion']}")

            # 4. 生成LLM健康建议
            if llm.get_status()['api_configured']:
                print("\n💡 AI健康建议:")
                suggestion = llm.generate_health_suggestion(
                    temperature=25.0,
                    humidity=60.0,
                    body_temp=36.5,
                    emotion=dominant_emotion,
                    skin_score=skin_result['skin_score'] if skin_result else None
                )
                print(f"   {suggestion}")
            else:
                print("\n⚠️ DeepSeek API未配置，无法生成AI建议")

            print("-"*60)

    cap.release()
    cv2.destroyAllWindows()


def main():
    """主函数"""
    print("=" * 60)
    print("AI模块测试菜单")
    print("=" * 60)
    print("1. 人脸情绪识别")
    print("2. 皮肤状态分析")
    print("3. DeepSeek大模型对话")
    print("4. 综合健康分析")
    print("0. 退出")
    print("=" * 60)

    choice = input("\n请选择测试项目 (0-4): ").strip()

    if choice == '1':
        test_emotion_recognition()
    elif choice == '2':
        test_skin_analysis()
    elif choice == '3':
        test_llm_chat()
    elif choice == '4':
        test_combined_analysis()
    elif choice == '0':
        print("退出测试")
    else:
        print("无效选择")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
    except Exception as e:
        print(f"\n\n测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

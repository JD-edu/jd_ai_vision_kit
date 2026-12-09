import cv2

def test_dual_cameras():
    # 0번 카메라와 1번 카메라 연결 시도
    cap0 = cv2.VideoCapture(0)
    cap1 = cv2.VideoCapture(1)

    # 카메라가 정상적으로 열렸는지 확인
    if not cap0.isOpened():
        print("0번 카메라를 열 수 없습니다.")
    if not cap1.isOpened():
        print("1번 카메라를 열 수 없습니다.")

    print("테스트를 종료하려면 'q' 키를 누르세요.")

    while True:
        # 각 카메라로부터 프레임 읽기
        ret0, frame0 = cap0.read()
        ret1, frame1 = cap1.read()

        # 읽기 성공 시 화면에 표시
        if ret0:
            cv2.imshow('Camera 0', frame0)
        if ret1:
            cv2.imshow('Camera 1', frame1)

        # 'q' 키를 누르면 반복문 종료
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # 자원 해제
    cap0.release()
    #cap1.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    test_dual_cameras()
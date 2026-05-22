# 김병수 프로필 홈페이지

개인 소개 페이지입니다. 인터넷에 올리면 링크로 누구에게나 공유할 수 있습니다.

## 로컬에서 미리보기

`profile-site` 폴더에서:

```powershell
# Python이 있으면
python -m http.server 8080

# 또는 index.html을 브라우저로 직접 열기
start index.html
```

브라우저에서 `http://localhost:8080` 접속

## 인터넷에 올려서 공유하기 (가장 쉬운 방법)

### Netlify Drop (추천, 1분)

1. https://app.netlify.com/drop 접속
2. `profile-site` **폴더 전체**를 드래그 앤 드롭
3. 생성된 URL (예: `https://happy-name-123.netlify.app`)을 친구에게 전송

### GitHub Pages

1. GitHub에 새 저장소 생성
2. `profile-site` 안의 파일들을 저장소 루트에 업로드
3. Settings → Pages → Source: main branch
4. `https://사용자명.github.io/저장소명/` 주소로 공유

## 파일 구성

- `index.html` — 메인 페이지
- `styles.css` — 디자인
- `script.js` — 메뉴, 비밀 토글, 링크 복사
- `images/` — 프로필 사진

## 수정 방법

이력·문구는 `index.html`에서 바꾸면 됩니다. 사진은 `images/` 폴더 파일을 교체하세요.

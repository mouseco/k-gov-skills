# 외부 참고 자료

모션·화면 아이디어가 막힐 때 보는 곳. 내용은 각 작성자 소유라 **원문 프롬프트·코드를 스킬이나 결과물에 그대로 옮기지 않는다.** 아이디어와 원칙만 가져와 `motion-style.md` 토큰으로 다시 짓는다. 2026-12-04 확인.

| 자료 | 무엇 | 쓰는 법 | 주의 |
|---|---|---|---|
| [awesome-opus5-5-videos](https://github.com/yihui-dev/awesome-opus5-5-videos) (MIT 목록, 별 1.7만) | Claude로 만든 모션 영상 703개의 프롬프트 모음(모션그래픽·설명·3D·게임). `prompts/작성자-번호.md`, 원본 영상 링크 | 효과 이름으로 검색해 구도·박자 아이디어를 얻는다. 특히 볼 만한 것: UI 모션 루프(`flxrnc-251921.md`: 0.5s 박자 격자·닫힌식 스프링·순수 `renderAt(t)`), 프레임 검증(`0xkarmi-129839.md`: 결정적 렌더·이음매 검사), GSAP 타이밍 검증(`fleyta88-443662.md`: 카드 280/제목 220/메타 160ms·간격 60ms, Playwright로 프레임 넘김 검사), 슬라이더+내레이션 설명 덱(`drake5112-661428.md`), 위젯 카드 등장(`khlaseek-dsgner-877659.md`) | 목록은 MIT여도 각 프롬프트·영상은 작성자 소유. 일부는 프롬프트 일부만 공개 |
| [motion.dev UI 갤러리](https://motion.dev/ui) | React용 Motion 라이브러리의 컴포넌트 갤러리(배럴·커버플로·카드 더미 등 배치 전환) | 배치 전환 아이디어만 참고. 우리 덱은 React 없는 한 파일 HTML이라 직접 쓰지 않는다 | Gallery 등은 유료(Motion+) |
| VibePrompts (이름이 같은 사이트 여럿: [vibeprompts.pages.dev](https://vibeprompts.pages.dev/) 등) | 웹사이트 제작용 프롬프트 모음 | 랜딩·섹션 구성 아이디어 정도 | 인스타 릴스가 가리킨 사이트가 어느 것인지 확인하지 못함 |
| 인스타 리드어세상 「클로드 모션, 어디까지 될까?」(2026-11-17) | 같은 스타일 파일로 만든 16종 모션 시연 | `motion-style.md`·효과 카탈로그 4절의 근거 | 프롬프트·스타일 파일은 댓글+팔로우 DM 배포라 받지 않음 |
| [skills.sh](https://skills.sh) · [find-skills](https://skills.sh/vercel-labs/skills/find-skills) (vercel-labs, 설치 470만) | 공개 에이전트 스킬 디렉터리와, 할 일을 말하면 거기서 맞는 스킬을 찾아 주는 스킬. `npx skills find 검색어` / `npx skills add 저장소 --skill 이름` | 새 기능이 필요할 때 먼저 검색. 모션 영상 쪽 후보: heygen-com/hyperframes(`motion-graphics`·`slideshow`·`hyperframes-animation`, HTML로 영상 만드는 프레임워크), remotion-dev/skills(React 기반 영상). 고르는 기준: 설치 1천 이상, 공식·유명 출처, 보안 감사 결과 | 설치는 외부 코드 내려받기라 사용자 허락 후에만. 설치 전 SKILL.md와 스크립트를 읽는다. find-skills 자체도 Snyk 감사 WARN(2026-12-04) |

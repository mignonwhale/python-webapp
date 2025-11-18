#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
위시캣 프로젝트 정보 추출 도구
작성일: 2025.01
"""

from bs4 import BeautifulSoup
import re
import sys
import os
from datetime import datetime

class WishketParser:
    """위시캣 프로젝트 HTML 파서"""
    
    def __init__(self):
        self.project_info = {
            '프로젝트명': '',
            '등록일자': '',
            '모집마감일': '',
            '예상금액': '',
            '예상기간': '',
            '기획상태': '',
            '관련기술': '',
            '업무내용': '',
            '지원자 필수 요건': ''
        }
    
    def clean_text(self, text):
        """텍스트 정리"""
        if not text:
            return ""
        # HTML 태그 제거
        text = re.sub(r'<[^>]+>', '', text)
        # 특수문자 및 과도한 공백 제거
        text = re.sub(r'\s+', ' ', text)
        # 깨진 문자 패턴 제거
        text = re.sub(r'[�]+', '', text)
        return text.strip()
    
    def extract_from_html(self, html_file_path):
        """HTML 파일에서 정보 추출"""
        try:
            # 파일 읽기
            with open(html_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # BeautifulSoup 파싱
            soup = BeautifulSoup(content, 'html.parser')
            text_content = soup.get_text()
            
            # 1. 프로젝트명 추출
            self._extract_project_name(soup, content)
            
            # 2. 날짜 정보 추출
            self._extract_dates(text_content, content)
            
            # 3. 예산 정보 추출
            self._extract_budget(text_content)
            
            # 4. 기획상태 추출
            self._extract_planning_status(text_content, soup)
            
            # 5. 기술 스택 추출
            self._extract_technologies(text_content, soup)
            
            # 6. 업무내용 추출
            self._extract_work_content(text_content, soup)
            
            # 7. 지원자격 추출
            self._extract_requirements(text_content, soup)
            
            return self.project_info
            
        except Exception as e:
            print(f"파싱 오류: {e}")
            return self.project_info
    
    def _extract_project_name(self, soup, content):
        """프로젝트명 추출"""
        # 방법 1: title 태그
        title_tag = soup.find('title')
        if title_tag:
            title = self.clean_text(title_tag.text)
            title = re.sub(r'\s*\|\s*위시캣.*$', '', title)
            if title:
                self.project_info['프로젝트명'] = title
                return
        
        # 방법 2: og:title 메타 태그
        og_match = re.search(r'og:title.*?content="([^"]*?)"', content, re.DOTALL)
        if og_match:
            title = self.clean_text(og_match.group(1))
            title = re.sub(r'\s*\|\s*위시캣.*$', '', title)
            if title:
                self.project_info['프로젝트명'] = title
                return
        
        # 방법 3: h1 태그
        h1 = soup.find('h1')
        if h1:
            self.project_info['프로젝트명'] = self.clean_text(h1.text)
    
    def _extract_dates(self, text_content, content):
        """날짜 정보 추출"""
        # 등록일자 패턴 (띄어쓰기 포함, 점 포함)
        reg_patterns = [
            r'등록\s+일자\s+(\d{4}\.\d{1,2}\.\d{1,2}\.?)',  # "등록 일자 2025.10.20."
            r'등록 일자\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})',
            r'등록일\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})',
            r'작성일\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})'
        ]

        for pattern in reg_patterns:
            match = re.search(pattern, text_content)
            if match:
                date_str = match.group(1).replace('-', '.').replace('/', '.').rstrip('.')
                self.project_info['등록일자'] = date_str
                break
        
        # 모집마감일 패턴
        deadline_patterns = [
            r'모집\s+마감일\s*</p>\s*</div>\s*<p[^>]*>\s*(\d{4})년\s+(\d{1,2})월\s+(\d{1,2})일',  # HTML 구조 포함
            r'모집\s+마감일[^>]*>([^<]*?)(\d{4})년\s+(\d{1,2})월\s+(\d{1,2})일',
            r'모집\s+마감일[^0-9]*(\d{4})년\s+(\d{1,2})월\s+(\d{1,2})일',  # 간단한 버전
            r'모집\s*마감\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})',
            r'마감일\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})',
            r'지원\s*마감\s*[:：]\s*(\d{4}[.\-/]\d{1,2}[.\-/]\d{1,2})'
        ]

        for pattern in deadline_patterns:
            match = re.search(pattern, content)  # HTML content에서 검색
            if match:
                groups = match.groups()
                # 년월일 형식 찾기
                if len(groups) >= 3:
                    # 마지막 3개 그룹이 년월일
                    year, month, day = groups[-3], groups[-2], groups[-1]
                    if year.isdigit() and month.isdigit() and day.isdigit():
                        date_str = f"{year}.{month.zfill(2)}.{day.zfill(2)}"
                        self.project_info['모집마감일'] = date_str
                        break
                else:
                    date_str = groups[0].replace('-', '.').replace('/', '.')
                    self.project_info['모집마감일'] = date_str
                    break
    
    def _extract_budget(self, text_content):
        """예산 정보 추출"""
        # 예상금액 패턴
        amount_patterns = [
            r'예상\s*금액\s*[:：]?\s*([0-9,]+\s*원|협의)',
            r'프로젝트\s*금액\s*[:：]?\s*([0-9,]+\s*원|협의)',
            r'예산\s*[:：]?\s*([0-9,]+\s*원|협의)'
        ]
        
        for pattern in amount_patterns:
            match = re.search(pattern, text_content)
            if match:
                self.project_info['예상금액'] = match.group(1).strip()
                break
        
        # 예상기간 패턴
        period_patterns = [
            r'예상\s*기간\s*[:：]?\s*(\d+\s*일|\d+\s*개월|\d+\s*주|협의)',
            r'프로젝트\s*기간\s*[:：]?\s*(\d+\s*일|\d+\s*개월|\d+\s*주|협의)',
            r'작업\s*기간\s*[:：]?\s*(\d+\s*일|\d+\s*개월|\d+\s*주|협의)'
        ]
        
        for pattern in period_patterns:
            match = re.search(pattern, text_content)
            if match:
                self.project_info['예상기간'] = match.group(1).strip()
                break
    
    def _extract_planning_status(self, text_content, soup):
        # 1. '기획 상태' 레이블이 포함된 특정 클래스의 <p> 태그 찾기
        # 이 태그는 관련 섹션의 제목임을 확인하는 기준이 됩니다.
        planning_label = soup.find('p', class_='condition-label body-2 text500', string='기획 상태')

        if planning_label:
            # 2. 관련 기술 영역의 최상위 부모 요소 (div.project-detail-condition-row) 찾기
            # <p> -> <div class="condition-title"> -> <div class="project-detail-condition-row">
            planning_section = planning_label.parent.parent
            
            if planning_section:
                # 3. 실제 상태 데이터가 들어있는 <p class="condition-data..."> 태그 찾기
                data_tag = planning_section.find('p', class_='condition-data body-2 text900')
                
                if data_tag:
                    # 상세 정보(<span class="condition-detail...">)를 따로 추출합니다.
                    detail_span = data_tag.find('span', class_='condition-detail body-3 text500')
                    
                    # 메인 상태(텍스트)를 추출합니다.
                    # .contents[0]를 사용하여 상세 정보를 제외한 첫 번째 텍스트 노드를 가져오고 strip()으로 공백을 제거합니다.
                    # 또는 data_tag.get_text(strip=True)를 사용하여 모든 텍스트를 한 번에 가져와서 처리할 수도 있습니다.
                    
                    # 여기서는 상세 정보와 메인 정보를 분리하여 추출 후 결합합니다.
                    main_status = ""
                    if data_tag.contents and data_tag.contents[0].strip():
                        # '상세한 기획 문서가 존재'와 같이 img 태그 이전의 텍스트 노드를 추출
                        main_status = data_tag.contents[0].strip()

                    detail_status = detail_span.get_text(strip=True) if detail_span else "상세 정보 없음"
            
        if main_status:
                # 최종 결과 문자열 생성
                self.project_info['기획상태'] = f"메인 상태: {main_status}\n상세 문서: {detail_status}"
        else:
            self.project_info['기획상태'] = "기획 상태 정보를 찾을 수 없습니다."
    
    def _extract_technologies(self, text_content, soup):
        """기술 스택 추출"""
        """
        BeautifulSoup 객체에서 '관련 기술' 섹션의 기술 목록을 추출합니다.

        :param text_content: 원본 HTML 문자열
        :param soup: BeautifulSoup 객체
        :return: 추출된 기술 목록을 담은 리스트. 기술을 찾지 못하면 빈 리스트 반환.
        """
        technologies = []

        # 1. '관련 기술' 레이블이 포함된 특정 클래스의 <p> 태그 찾기
        # 이 태그는 관련 기술 섹션의 제목임을 확인하는 기준이 됩니다.
        tech_label = soup.find('p', class_='condition-label body-2 text500', string='관련 기술')

        if tech_label:
            # 2. 관련 기술 영역의 최상위 부모 요소 (div.project-detail-condition-row) 찾기
            # .parent를 여러 번 사용하여 원하는 부모 요소까지 올라갑니다.
            # <p> -> <div class="condition-title"> -> <div class="project-detail-condition-row">
            tech_section = tech_label.parent.parent
            
            if tech_section:
                # 3. 해당 영역 내에서 실제 기술 이름이 들어있는 모든 태그를 찾기
                # 제공된 구조 (<div class="subcategory-box body-3 text600">)를 사용합니다.
                skill_boxes = tech_section.find_all('div', class_='subcategory-box body-3 text600')
                
                # 4. 각 태그에서 텍스트 추출
                for box in skill_boxes:
                    technology_name = box.get_text(strip=True)
                    if technology_name:
                        technologies.append(technology_name)
        
        if technologies:
             self.project_info['관련기술'] = technologies
        else:
            self.project_info['관련기술'] = ["관련 기술 목록을 찾을 수 없습니다."]
    
    def _extract_work_content(self, text_content, soup):
        """
        업무 내용(<div class="project-description">)을 추출하되,
        내부에 있는 모든 <h2> 태그의 내용은 제외합니다.
        """
        # 1. <div class="project-description"> 태그 찾기
        description_div = soup.find('div', class_='project-description')

        if description_div:
            # 2. <h2> 태그 내용 제외 로직 추가 (핵심)
            # find_all()로 모든 <h2> 태그를 찾은 후, decompose()로 DOM에서 제거합니다.
            for h2_tag in description_div.find_all('h2'):
                h2_tag.decompose()
            
            # 3. <h2> 태그가 제거된 후의 텍스트 추출 및 정리
            work_content = description_div.get_text(separator="\n", strip=True)

            # 4. 불필요한 빈 줄 및 과도한 공백 정리
            work_content = re.sub(r'\n\s*\n', '\n\n', work_content).strip()
            
            # 5. 추출된 데이터를 클래스 속성에 저장
            self.project_info['업무내용'] = work_content
        else:
            self.project_info['업무내용'] = "업무 내용을 포함하는 <div class=\"project-description\"> 태그를 찾을 수 없습니다."
    
    def _extract_requirements(self, text_content, soup):
        """지원자 필수 요건 추출"""
        description_div = soup.find('div', class_='recruit-condition-detail-box')
        if description_div:
            for h3_tag in description_div.find_all('h3'):
                h3_tag.decompose()
            requirements = description_div.get_text(separator="\n", strip=True)
            requirements = re.sub(r'\n\s*\n', '\n\n', requirements).strip()
            self.project_info['지원자 필수 요건'] = requirements
        else:
            self.project_info['지원자 필수 요건'] = "지원자 필수 요건을 포함하는 <div class=\"recruit-condition-detail-box\"> 태그를 찾을 수 없습니다."
       

def create_markdown(project_info, output_path):
    """마크다운 파일 생성"""
    
    # 현재 시간
    now = datetime.now().strftime("%Y.%m.%d %H:%M")
    
    md_content = f"""# 위시캣 프로젝트 정보

*추출일시: {now}*

## 📋 기본 정보

### **프로젝트명**
{project_info['프로젝트명'] or '❌ 정보 없음'}

### **일정**
| 항목 | 내용 |
|------|------|
| 등록일자 | {project_info['등록일자'] or '정보 없음'} |
| 모집마감일 | {project_info['모집마감일'] or '정보 없음'} |

### **예산 및 기간**
| 항목 | 내용 |
|------|------|
| 예상금액 | {project_info['예상금액'] or '정보 없음'} |
| 예상기간 | {project_info['예상기간'] or '정보 없음'} |

### **기획상태**
{project_info['기획상태'] or '정보 없음'}

---

## 🔧 프로젝트 상세

### **관련기술**
{project_info['관련기술'] or '정보 없음'}

### **업무내용**
{project_info['업무내용'] or '정보 없음'}

### **지원자 필수 요건**
{project_info['지원자 필수 요건'] or '정보 없음'}

---

"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    
    return md_content

def main():
    """메인 함수"""
    import argparse

    parser = argparse.ArgumentParser(description='위시캣 프로젝트 정보 추출기')
    parser.add_argument('input', nargs='?',
                       default='input/input.html',
                       help='입력 HTML 파일 경로')
    parser.add_argument('-o', '--output',
                       default='output/output.md',
                       help='출력 마크다운 파일 경로')
    
    args = parser.parse_args()
    
    # 파서 실행
    parser_obj = WishketParser()
    
    print(f"📂 입력 파일: {args.input}")
    
    if not os.path.exists(args.input):
        print("❌ 입력 파일을 찾을 수 없습니다!")
        sys.exit(1)
    
    # 정보 추출
    project_info = parser_obj.extract_from_html(args.input)
    
    # 결과 출력
    print("\n" + "="*50)
    print("📋 추출된 정보:")
    print("="*50)
    
    extracted_count = 0
    for key, value in project_info.items():
        if value:
            extracted_count += 1
            display = value[:60] + "..." if len(value) > 60 else value
            print(f"✅ {key}: {display}")
        else:
            print(f"❌ {key}: 정보 없음")
    
    # 마크다운 생성
    md_content = create_markdown(project_info, args.output)
    
    print("\n" + "="*50)
    print(f"📄 마크다운 파일 생성: {args.output}")
    print(f"📊 추출률: {extracted_count}/9 항목 ({extracted_count*100//9}%)")
    print("="*50)
    
    # 추출 실패 시 안내
    if extracted_count < 3:
        print("\n⚠️  추출된 정보가 적습니다.")
        print("다음을 확인해주세요:")
        print("1. HTML 파일이 완전한 위시캣 프로젝트 페이지인지 확인")
        print("2. 브라우저에서 '페이지 소스 보기'로 저장한 파일 사용")
        print("3. 파일 인코딩이 UTF-8인지 확인")

if __name__ == "__main__":
    main()

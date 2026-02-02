"""
GoogleカレンダーAPIを使用してカレンダーに予定を追加するスクリプト
サービスアカウント認証を使用
"""

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from datetime import datetime, timedelta
import json
import os


class CalendarEventCreator:
    """Googleカレンダーにイベントを追加するクラス"""
    
    def __init__(self, credentials_path, calendar_id=None):
        """
        初期化
        
        Args:
            credentials_path (str): サービスアカウントの認証情報JSONファイルのパス
            calendar_id (str): カレンダーID（Noneの場合はプライマリカレンダー）
        """
        self.credentials_path = credentials_path
        self.calendar_id = calendar_id or 'primary'
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """サービスアカウントで認証を行う"""
        try:
            # サービスアカウントの認証情報を読み込む
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/calendar']
            )
            
            # カレンダーAPIサービスを構築
            self.service = build('calendar', 'v3', credentials=credentials)
            print("認証に成功しました")
        except FileNotFoundError:
            raise FileNotFoundError(f"認証情報ファイルが見つかりません: {self.credentials_path}")
        except json.JSONDecodeError:
            raise ValueError(f"認証情報ファイルの形式が正しくありません: {self.credentials_path}")
        except Exception as e:
            raise Exception(f"認証中にエラーが発生しました: {str(e)}")
    
    def create_event(self, summary, start_datetime, end_datetime=None, 
                     description=None, location=None, timezone='Asia/Tokyo'):
        """
        カレンダーにイベントを追加する
        
        Args:
            summary (str): イベントのタイトル
            start_datetime (str or datetime): 開始日時 (ISO形式の文字列またはdatetimeオブジェクト)
            end_datetime (str or datetime, optional): 終了日時 (Noneの場合は開始から1時間後)
            description (str, optional): イベントの説明
            location (str, optional): イベントの場所
            timezone (str): タイムゾーン（デフォルト: Asia/Tokyo）
        
        Returns:
            dict: 作成されたイベントの情報
        """
        try:
            # 日時をISO形式の文字列に変換
            if isinstance(start_datetime, datetime):
                start_iso = start_datetime.isoformat()
            else:
                start_iso = start_datetime
            
            if end_datetime is None:
                # 終了日時が指定されていない場合、開始から1時間後
                if isinstance(start_datetime, datetime):
                    end_dt = start_datetime + timedelta(hours=1)
                else:
                    start_dt = datetime.fromisoformat(start_datetime.replace('Z', '+00:00'))
                    end_dt = start_dt + timedelta(hours=1)
                end_iso = end_dt.isoformat()
            else:
                if isinstance(end_datetime, datetime):
                    end_iso = end_datetime.isoformat()
                else:
                    end_iso = end_datetime
            
            # イベントの情報を構築
            event = {
                'summary': summary,
                'start': {
                    'dateTime': start_iso,
                    'timeZone': timezone,
                },
                'end': {
                    'dateTime': end_iso,
                    'timeZone': timezone,
                },
            }
            
            # オプション項目を追加
            if description:
                event['description'] = description
            if location:
                event['location'] = location
            
            # イベントを作成
            created_event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event
            ).execute()
            
            print(f"イベントが作成されました: {created_event.get('htmlLink')}")
            return created_event
            
        except HttpError as error:
            print(f"HTTPエラーが発生しました: {error}")
            raise
        except Exception as e:
            print(f"イベント作成中にエラーが発生しました: {str(e)}")
            raise
    
    def list_events(self, max_results=10, time_min=None):
        """
        カレンダーのイベント一覧を取得する
        
        Args:
            max_results (int): 取得する最大件数
            time_min (str or datetime, optional): 取得開始日時
        
        Returns:
            list: イベントのリスト
        """
        try:
            if time_min is None:
                time_min = datetime.utcnow().isoformat() + 'Z'
            elif isinstance(time_min, datetime):
                time_min = time_min.isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=time_min,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            return events
            
        except HttpError as error:
            print(f"HTTPエラーが発生しました: {error}")
            raise
    
    def list_calendars(self):
        """
        アクセス可能なカレンダー一覧を取得する
        
        Returns:
            list: カレンダーのリスト
        """
        try:
            calendar_list = self.service.calendarList().list().execute()
            calendars = calendar_list.get('items', [])
            return calendars
        except HttpError as error:
            print(f"HTTPエラーが発生しました: {error}")
            raise


def main():
    """使用例"""
    # 認証情報ファイルのパス（実際のパスに置き換えてください）
    CREDENTIALS_PATH = 'service_account_credentials.json'
    
    # カレンダーID（サービスアカウントのメールアドレスまたは共有カレンダーのID）
    # プライマリカレンダーの場合は 'primary' を使用
    CALENDAR_ID = 's.01k@docomo.ne.jp'
    
    # CalendarEventCreatorのインスタンスを作成
    creator = CalendarEventCreator(CREDENTIALS_PATH, CALENDAR_ID)
    
    # イベントを作成
    # 例1: 現在から1時間後から2時間後のイベント
    start_time = datetime.now() + timedelta(hours=1)
    end_time = start_time + timedelta(hours=1)
    
    event = creator.create_event(
        summary='会議',
        start_datetime=start_time,
        end_datetime=end_time,
        description='重要な会議です',
        location='会議室A'
    )
    
    print(f"作成されたイベントID: {event.get('id')}")
    
    # 例2: ISO形式の文字列で指定
    # event2 = creator.create_event(
    #     summary='打ち合わせ',
    #     start_datetime='2024-12-25T14:00:00',
    #     end_datetime='2024-12-25T15:00:00',
    #     description='クライアントとの打ち合わせ',
    #     location='本社'
    # )


if __name__ == '__main__':
    main()

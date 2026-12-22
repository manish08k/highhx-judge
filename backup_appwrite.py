import os
from production import Settings
from appwrite_cloud import AppwriteClient
if __name__=='__main__':
    path=Settings().database
    if not path.is_file(): raise SystemExit('Database does not exist')
    result=AppwriteClient().backup(path,os.environ['APPWRITE_BACKUP_BUCKET'])
    print('Backup file ID:',result['$id'])

import os
from urllib.parse import quote_plus
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv()

def conectar_mongo(user, password):
    """abre la conexion a mongoDB con el indicado y devuelve (cliente, db)"""
    host=os.getenv("MONGO_HOST","localhost")
    port=os.getenv("MONGO_PORT","27017")
    db_name=os.getenv("MONGO_DB","gym_ironpulse")

    user_esc = quote_plus(user)
    pass_esc = quote_plus(password)

    uri = f"mongodb://{user_esc}:{pass_esc}@{host}:{port}/{db_name}?authSource={db_name}"
    client = MongoClient(uri, serverselectiontimeoutms=3000)

    client.admin.command("ping")

    return client, client[db_name]



from fastapi import FastAPI, Body, Path, Query, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Optional
from user_jwt import createToken, validateToken
from fastapi.security import HTTPBearer
from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware

app=FastAPI(
    title='Aprendiendo FastAPI',
    description='Una api en los primeros pasos',
    version='0.0.1'
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class User(BaseModel):
    email: str
    password: str

Base.metadata.create_all(bind=engine)

class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(default='Titulo de la pelicula', min_length=5, max_length=60)
    overview: str = Field(default='Descripcion de la pelicula', min_length=15, max_length=300)
    year: int = Field(default=0000)
    rating: float = Field(ge=1, le=10)
    category: str = Field(min_length=3, max_length=15, default='Aqui va la categoria')

class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        data = validateToken(auth.credentials)
        if data['email'] != 'admin@gmail.com':
            raise HTTPException(status_code=403, detail='Credenciales incorrectas')

@app.post('/login', tags=['authentication'])
def login(user: User):
    if user.email == 'admin@gmail.com' and user.password == '123':
        token: str = createToken(user.dict())
        print(token)
        return JSONResponse(status_code=200, content={"token": token})

@app.get("/", tags=['inicio'])
def read_root():
    return HTMLResponse('<h2>Hola mundo!</h2>')

@app.get('/movies', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    result = db.query(ModelMovie).all()
    return JSONResponse(status_code=200, content=jsonable_encoder(result))

movies = [
    {
        'id': 1,
        'title': 'El Padrino',
        'overview': "El Padrino es una película de 1972 dirigida por Francis Ford Coppola ...",
        'year': '1972',
        'rating': 9.2,
        'category': 'Crimen'
    }
]

@app.get('/movies/{id}', tags=['Movies'], status_code=200)
def get_movie(id: int = Path(ge=1, le=100)):
    for item in movies:
        if item["id"] == id:
            return item
    return []

@app.get('/movies/', tags=['Movies'])
def get_movies_by_category(category: str = Query(min_length=3, max_length=15)):
    return category

@app.post('/movies',  tags=['Movies'], status_code=201)
def create_movie( movie: Movie):
    db = Session()
    newMovie = ModelMovie(**movie.dict())
    db.add(newMovie)
    db.commit()
    return  JSONResponse(status_code=201 , content={'message': 'Se ha cargado una nueva pelicula', 'movie': [movie.dict() for m in movies]})

@app.put('/movies/{id}', tags=['Movies'], status_code=200)
def update_movie(
    id: int,
    title: str = Body(),
    overview: str = Body(),
    year: int = Body(),
    rating: float = Body(),
    category: str = Body(),
):
    for item in movies:
        if item["id"] == id:
            item['title'] = title,
            item['overview'] = overview,
            item['year'] = year,
            item['rating'] = rating,
            item['category'] = category,
            return movies

@app.delete('/movies/{id}', tags=['Movies'], status_code=200)
def delete_movie(id: int):
    db = Session()
    result = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not result:
        return JSONResponse(status_code=404, content={'message': 'Película no encontrada'})
    db.delete(result)
    db.commit()
    return JSONResponse(status_code=200, content={'message': 'Se ha eliminado una película'})

@app.put('/movies/{id}', tags=['Movies'])
def update_movie(id: int, movie: Movie):
    db = Session()
    result = db.query(ModelMovie).filter(ModelMovie.id == id).first()
    if not result:
        return JSONResponse(status_code=404, content={'message': 'Película no encontrada'})
    result.title = movie.title
    result.overview = movie.overview
    result.year = movie.year
    result.rating = movie.rating
    result.category = movie.category
    db.commit()
    return JSONResponse(status_code=200, content={'message': 'Se ha modificado la película'})


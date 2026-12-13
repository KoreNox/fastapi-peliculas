from fastapi import FastAPI, Path, Query, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
from user_jwt import createToken, validateToken
from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie

app = FastAPI(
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

Base.metadata.create_all(bind=engine)


class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        data = validateToken(auth.credentials)
        if data['email'] != 'admin@gmail.com':
            raise HTTPException(status_code=403, detail='Credenciales incorrectas')


class User(BaseModel):
    email: str
    password: str


class Movie(BaseModel):
    id: Optional[int] = None
    title: str = Field(min_length=1, max_length=100)
    overview: Optional[str] = Field(default="", max_length=500)
    year: int = Field(ge=1900, le=2026)
    rating: float = Field(ge=0.0, le=10.0)
    category: str = Field(min_length=1, max_length=50)


@app.get('/', tags=['Inicio'])
def read_root():
    return HTMLResponse('<h2>API de Películas con FastAPI</h2>')


@app.post('/login', tags=['authentication'])
def login(user: User):
    if user.email == 'admin@gmail.com' and user.password == '123':
        token: str = createToken(user.dict())
        return JSONResponse(status_code=200, content={"token": token})
    return JSONResponse(status_code=401, content={'message': 'Credenciales incorrectas'})


@app.get('/movies', tags=['Movies'], dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    try:
        result = db.query(ModelMovie).all()
        return JSONResponse(status_code=200, content=jsonable_encoder(result))
    finally:
        db.close()


@app.get('/movies/{id}', tags=['Movies'])
def get_movie(id: int = Path(ge=1)):
    db = Session()
    try:
        result = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not result:
            return JSONResponse(status_code=404, content={'message': 'No se encontró la película'})
        return JSONResponse(status_code=200, content=jsonable_encoder(result))
    finally:
        db.close()


@app.get('/movies/', tags=['Movies'])
def get_movies_by_category(category: str = Query(min_length=1, max_length=50)):
    db = Session()
    try:
        result = db.query(ModelMovie).filter(ModelMovie.category == category).all()
        if not result:
            return JSONResponse(status_code=404, content={'message': 'No se encontraron películas en esa categoría'})
        return JSONResponse(status_code=200, content=jsonable_encoder(result))
    finally:
        db.close()


@app.post('/movies', tags=['Movies'], status_code=201)
def create_movie(movie: Movie):
    db = Session()
    try:
        new_movie = ModelMovie(**movie.dict(exclude={"id"}))
        db.add(new_movie)
        db.commit()
        db.refresh(new_movie)
        return JSONResponse(
            status_code=201,
            content={
                "message": "Se ha cargado una nueva pelicula",
                "movie": jsonable_encoder(new_movie)
            }
        )
    finally:
        db.close()


@app.put('/movies/{id}', tags=['Movies'])
def update_movie(id: int, movie: Movie):
    db = Session()
    try:
        result = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not result:
            return JSONResponse(status_code=404, content={'message': 'Película no encontrada'})
        result.title = movie.title
        if movie.overview is not None:
            result.overview = movie.overview
        result.year = movie.year
        result.rating = movie.rating
        result.category = movie.category
        db.commit()
        return JSONResponse(status_code=200, content={'message': 'Se ha modificado la película'})
    finally:
        db.close()


@app.delete('/movies/{id}', tags=['Movies'], status_code=200)
def delete_movie(id: int):
    db = Session()
    try:
        result = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if not result:
            return JSONResponse(status_code=404, content={'message': 'Película no encontrada'})
        db.delete(result)
        db.commit()
        return JSONResponse(status_code=200, content={'message': 'Se ha eliminado una película'})
    finally:
        db.close()
